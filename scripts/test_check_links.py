#!/usr/bin/env python3
"""Unit tests for README link extraction and classification."""

from __future__ import annotations

import unittest
from unittest.mock import patch

from scripts import check_links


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


class ClassificationTest(unittest.TestCase):
    def test_http_400_is_warning_not_dead(self) -> None:
        with patch.object(
            check_links,
            "request_status",
            return_value=(400, "HTTP Error 400", None),
        ):
            result = check_links.check_url("https://example.com", timeout=1, retries=0)
        self.assertEqual(result["classification"], "warn")

    def test_http_404_is_dead(self) -> None:
        with patch.object(
            check_links,
            "request_status",
            return_value=(404, "HTTP Error 404", None),
        ):
            result = check_links.check_url("https://example.com/missing", timeout=1, retries=0)
        self.assertEqual(result["classification"], "dead")

    def test_github_429_after_retries_is_unverified(self) -> None:
        with patch.object(
            check_links,
            "request_status",
            return_value=(429, "HTTP Error 429", 0),
        ), patch.object(check_links, "_sleep_for_retry"):
            result = check_links.check_url(
                "https://github.com/example/tool", timeout=1, retries=1
            )
        self.assertEqual(result["classification"], "unverified")

    def test_non_github_429_stays_warning(self) -> None:
        with patch.object(
            check_links,
            "request_status",
            return_value=(429, "HTTP Error 429", 0),
        ), patch.object(check_links, "_sleep_for_retry"):
            result = check_links.check_url("https://example.com", timeout=1, retries=0)
        self.assertEqual(result["classification"], "warn")

    def test_github_timeout_is_dead(self) -> None:
        with patch.object(
            check_links,
            "request_status",
            return_value=(None, "timed out", None),
        ):
            result = check_links.check_url(
                "https://github.com/example/tool", timeout=1, retries=0
            )
        self.assertEqual(result["classification"], "dead")

    def test_non_github_timeout_is_warning(self) -> None:
        with patch.object(
            check_links,
            "request_status",
            return_value=(None, "timed out", None),
        ):
            result = check_links.check_url("https://example.com", timeout=1, retries=0)
        self.assertEqual(result["classification"], "warn")

    def test_head_404_falls_back_to_get_success(self) -> None:
        responses = [
            (404, "HTTP Error 404", None),
            (200, None, None),
        ]

        def fake_request(url, timeout, method):
            return responses.pop(0)

        with patch.object(check_links, "request_status", side_effect=fake_request):
            result = check_links.check_url("https://www.kaggle.com", timeout=1, retries=0)
        self.assertEqual(result["classification"], "ok")
        self.assertEqual(result["status"], 200)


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
            status, error, retry_after = check_links.request_status(
                "https://example.com", timeout=1, method="GET"
            )
        self.assertEqual(status, 200)
        self.assertIsNone(error)
        self.assertIsNone(retry_after)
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
