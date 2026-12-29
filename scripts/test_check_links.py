#!/usr/bin/env python3
"""Unit tests for README link extraction and classification."""

from __future__ import annotations

import socket
import unittest
import urllib.error
from unittest.mock import patch

from scripts import check_links


def status_result(status, error=None, retry_after=None, error_kind=None):
    return (status, error, retry_after, error_kind)


class ExtractUrlsTest(unittest.TestCase):
    def test_extracts_markdown_and_html_urls(self) -> None:
        text = """
* [Tool](https://github.com/example/tool)
<a href="https://ethical.institute/mle.html">newsletter</a>
<img src="https://img.shields.io/badge/demo.svg">
"""
        self.assertEqual(
            check_links.extract_urls(text),
            [
                "https://github.com/example/tool",
                "https://ethical.institute/mle.html",
                "https://img.shields.io/badge/demo.svg",
            ],
        )

    def test_deduplicates_urls(self) -> None:
        text = "[A](https://example.com) and [B](https://example.com)"
        self.assertEqual(check_links.extract_urls(text), ["https://example.com"])


class GitHubHostTest(unittest.TestCase):
    def test_matches_real_github_hosts(self) -> None:
        self.assertTrue(check_links.is_github_url("https://github.com/example/tool"))
        self.assertTrue(check_links.is_github_url("https://api.github.com/repos/example/tool"))
        self.assertTrue(
            check_links.is_github_url("https://raw.githubusercontent.com/example/tool/main/README.md")
        )

    def test_rejects_lookalike_hosts(self) -> None:
        self.assertFalse(check_links.is_github_url("https://mygithub.com/example"))
        self.assertFalse(check_links.is_github_url("https://notgithub.com/example"))
        self.assertFalse(check_links.is_github_url("https://github.com.evil.example/example"))


class ClassificationTest(unittest.TestCase):
    def test_http_400_is_warning_not_dead(self) -> None:
        with patch.object(
            check_links,
            "request_status",
            return_value=status_result(400, "HTTP Error 400"),
        ):
            result = check_links.check_url("https://example.com", timeout=1, retries=0)
        self.assertEqual(result["classification"], "warn")

    def test_http_404_is_dead(self) -> None:
        with patch.object(
            check_links,
            "request_status",
            return_value=status_result(404, "HTTP Error 404"),
        ):
            result = check_links.check_url("https://example.com/missing", timeout=1, retries=0)
        self.assertEqual(result["classification"], "dead")

    def test_github_429_after_retries_is_unverified(self) -> None:
        with patch.object(
            check_links,
            "request_status",
            return_value=status_result(429, "HTTP Error 429", 0),
        ), patch.object(check_links, "_sleep_for_retry"):
            result = check_links.check_url(
                "https://github.com/example/tool", timeout=1, retries=1
            )
        self.assertEqual(result["classification"], "unverified")

    def test_non_github_429_stays_warning(self) -> None:
        with patch.object(
            check_links,
            "request_status",
            return_value=status_result(429, "HTTP Error 429", 0),
        ), patch.object(check_links, "_sleep_for_retry"):
            result = check_links.check_url("https://example.com", timeout=1, retries=0)
        self.assertEqual(result["classification"], "warn")

    def test_github_timeout_is_dead(self) -> None:
        with patch.object(
            check_links,
            "request_status",
            return_value=status_result(None, "timed out", None, "timeout"),
        ):
            result = check_links.check_url(
                "https://github.com/example/tool", timeout=1, retries=0
            )
        self.assertEqual(result["classification"], "dead")

    def test_non_github_timeout_is_warning(self) -> None:
        with patch.object(
            check_links,
            "request_status",
            return_value=status_result(None, "timed out", None, "timeout"),
        ):
            result = check_links.check_url("https://example.com", timeout=1, retries=0)
        self.assertEqual(result["classification"], "warn")

    def test_non_github_nxdomain_is_dead(self) -> None:
        with patch.object(
            check_links,
            "request_status",
            return_value=status_result(None, "Name or service not known", None, "dns"),
        ):
            result = check_links.check_url(
                "https://this-host-does-not-exist.invalid", timeout=1, retries=0
            )
        self.assertEqual(result["classification"], "dead")

    def test_non_github_connection_refused_is_dead(self) -> None:
        with patch.object(
            check_links,
            "request_status",
            return_value=status_result(None, "Connection refused", None, "refused"),
        ):
            result = check_links.check_url("https://example.com", timeout=1, retries=0)
        self.assertEqual(result["classification"], "dead")

    def test_head_404_falls_back_to_get_success(self) -> None:
        responses = [
            status_result(404, "HTTP Error 404"),
            status_result(200),
        ]

        def fake_request(url, timeout, method):
            return responses.pop(0)

        with patch.object(check_links, "request_status", side_effect=fake_request):
            result = check_links.check_url("https://www.kaggle.com", timeout=1, retries=0)
        self.assertEqual(result["classification"], "ok")
        self.assertEqual(result["status"], 200)


class TransportErrorTest(unittest.TestCase):
    def test_classifies_nxdomain(self) -> None:
        error = urllib.error.URLError(socket.gaierror(socket.EAI_NONAME, "Name or service not known"))
        self.assertEqual(check_links.classify_transport_error(error), "dns")

    def test_classifies_connection_refused(self) -> None:
        error = urllib.error.URLError(ConnectionRefusedError("Connection refused"))
        self.assertEqual(check_links.classify_transport_error(error), "refused")

    def test_classifies_timeout(self) -> None:
        error = urllib.error.URLError(TimeoutError("timed out"))
        self.assertEqual(check_links.classify_transport_error(error), "timeout")


class RequestStatusTest(unittest.TestCase):
    def test_get_reads_only_limited_body(self) -> None:
        class FakeResponse:
            status = 200
            headers = {}

            def __init__(self) -> None:
                self.read_sizes: list[int] = []

            def read(self, size: int = -1) -> bytes:
                self.read_sizes.append(size)
                return b"x" * size

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc, tb) -> None:
                return None

        fake = FakeResponse()
        with patch("urllib.request.urlopen", return_value=fake):
            status, error, retry_after, error_kind = check_links.request_status(
                "https://example.com", timeout=1, method="GET"
            )
        self.assertEqual(status, 200)
        self.assertIsNone(error)
        self.assertIsNone(retry_after)
        self.assertIsNone(error_kind)
        self.assertEqual(fake.read_sizes, [check_links.MAX_BODY_BYTES])


class RetryAfterTest(unittest.TestCase):
    def test_parses_delta_seconds(self) -> None:
        headers = {"Retry-After": "7"}
        self.assertEqual(check_links.retry_after_seconds(headers), 7.0)


class MainExitCodeTest(unittest.TestCase):
    def test_unverified_github_links_fail_the_job(self) -> None:
        path = self._write_readme("[Tool](https://github.com/example/tool)\n")
        fake_results = [
            {
                "url": "https://github.com/example/tool",
                "status": 429,
                "error": "HTTP Error 429",
                "classification": "unverified",
            }
        ]
        with patch.object(check_links, "check_urls", return_value=fake_results):
            code = check_links.main(["--readme", str(path)])
        self.assertEqual(code, 1)

    def test_dead_links_fail_the_job(self) -> None:
        path = self._write_readme("[Missing](https://example.com/missing)\n")
        fake_results = [
            {
                "url": "https://example.com/missing",
                "status": 404,
                "error": "HTTP Error 404",
                "classification": "dead",
            }
        ]
        with patch.object(check_links, "check_urls", return_value=fake_results):
            code = check_links.main(["--readme", str(path)])
        self.assertEqual(code, 1)

    def test_ok_links_pass_the_job(self) -> None:
        path = self._write_readme("[Example](https://example.com)\n")
        fake_results = [
            {
                "url": "https://example.com",
                "status": 200,
                "error": None,
                "classification": "ok",
            }
        ]
        with patch.object(check_links, "check_urls", return_value=fake_results):
            code = check_links.main(["--readme", str(path)])
        self.assertEqual(code, 0)

    def _write_readme(self, text: str):
        from pathlib import Path
        import tempfile

        handle = tempfile.NamedTemporaryFile("w", delete=False, encoding="utf-8")
        handle.write(text)
        handle.close()
        self.addCleanup(lambda: Path(handle.name).unlink(missing_ok=True))
        return Path(handle.name)


if __name__ == "__main__":
    unittest.main()
