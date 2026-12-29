#!/usr/bin/env python3
"""Check HTTP(S) links in README.md and fail on confirmed dead URLs.

Exit codes:
  0 — no confirmed dead links and no unverified GitHub URLs
  1 — one or more dead links, or GitHub URLs that stayed rate-limited
"""

from __future__ import annotations

import argparse
import concurrent.futures
import re
import socket
import ssl
import sys
import threading
import time
import urllib.error
import urllib.request
from collections import defaultdict
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Iterable
from urllib.parse import urlparse

MD_URL_RE = re.compile(r"\((https?://[^)\s]+)\)")
HTML_URL_RE = re.compile(
    r"""(?:href|src)\s*=\s*["'](https?://[^"']+)["']""",
    re.IGNORECASE,
)
USER_AGENT = (
    "awesome-production-machine-learning-link-check/1.0 "
    "(+https://github.com/EthicalML/awesome-production-machine-learning)"
)
FAIL_STATUSES = {404, 410, 451}
WARN_STATUSES = {400, 401, 403, 405, 429, 500, 502, 503, 504}
DEFAULT_TIMEOUT = 15
DEFAULT_WORKERS = 4
DEFAULT_RETRIES = 4
MAX_BODY_BYTES = 2048
MAX_RETRY_WAIT = 30
CONFIRMED_TRANSPORT_FAILURES = {"dns", "refused"}
_GITHUB_SEMAPHORE = threading.Semaphore(2)
DNS_FAILURE_MARKERS = (
    "name or service not known",
    "nodename nor servname",
    "no address associated with hostname",
    "nodename nor servname provided",
)
NXDOMAIN_ERRNOS = {
    getattr(socket, "EAI_NONAME", -2),
    getattr(socket, "EAI_NODATA", -5),
}


def extract_urls(text: str) -> list[str]:
    seen: set[str] = set()
    urls: list[str] = []
    candidates = MD_URL_RE.findall(text) + HTML_URL_RE.findall(text)
    for raw in candidates:
        url = raw.rstrip(".,;")
        if url not in seen:
            seen.add(url)
            urls.append(url)
    return urls


def is_github_url(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower().rstrip(".")
    return (
        host == "github.com"
        or host.endswith(".github.com")
        or host == "githubusercontent.com"
        or host.endswith(".githubusercontent.com")
    )


def retry_after_seconds(headers) -> float | None:
    if headers is None:
        return None
    value = headers.get("Retry-After")
    if not value:
        return None
    value = value.strip()
    try:
        return max(0.0, float(value))
    except ValueError:
        try:
            retry_at = parsedate_to_datetime(value)
        except (TypeError, ValueError, IndexError):
            return None
        if retry_at is None:
            return None
        delay = retry_at.timestamp() - time.time()
        return max(0.0, delay)


def classify_transport_error(exc: BaseException) -> str:
    reason = exc.reason if isinstance(exc, urllib.error.URLError) else exc
    message = str(reason).lower()
    if isinstance(reason, (TimeoutError, socket.timeout)) or "timed out" in message:
        return "timeout"
    if isinstance(reason, ConnectionRefusedError) or "connection refused" in message:
        return "refused"
    if isinstance(reason, socket.gaierror):
        if reason.errno in NXDOMAIN_ERRNOS or any(marker in message for marker in DNS_FAILURE_MARKERS):
            return "dns"
        return "other"
    if any(marker in message for marker in DNS_FAILURE_MARKERS):
        return "dns"
    return "other"


def request_status(
    url: str, timeout: int, method: str
) -> tuple[int | None, str | None, float | None, str | None]:
    req = urllib.request.Request(
        url,
        method=method,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "*/*",
        },
    )
    context = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=context) as response:
            if method == "GET":
                response.read(MAX_BODY_BYTES)
            return int(response.status), None, retry_after_seconds(response.headers), None
    except urllib.error.HTTPError as exc:
        try:
            exc.read(MAX_BODY_BYTES)
        except Exception:  # noqa: BLE001 — body drain is best-effort
            pass
        return int(exc.code), str(exc), retry_after_seconds(exc.headers), None
    except Exception as exc:  # noqa: BLE001 — surface any transport error to the caller
        return None, str(exc)[:200], None, classify_transport_error(exc)


def _sleep_for_retry(attempt: int, retry_after: float | None) -> None:
    if retry_after is None:
        delay = 0.5 * (attempt + 1)
    else:
        delay = retry_after
    time.sleep(min(MAX_RETRY_WAIT, delay))


def check_url(url: str, timeout: int, retries: int) -> dict:
    last_error = None
    last_status = None
    last_error_kind = None
    github = is_github_url(url)
    if github:
        _GITHUB_SEMAPHORE.acquire()
    try:
        for attempt in range(retries + 1):
            status, error, retry_after, error_kind = request_status(url, timeout, "HEAD")
            # Some hosts mishandle HEAD and return 404/405 while GET succeeds.
            if status in {400, 403, 404, 405, 410} or status is None:
                get_status, get_error, get_retry_after, get_error_kind = request_status(
                    url, timeout, "GET"
                )
                if get_status is not None:
                    status, error, retry_after, error_kind = (
                        get_status,
                        get_error,
                        get_retry_after,
                        get_error_kind,
                    )
                elif error is None:
                    error = get_error
                    retry_after = get_retry_after
                    error_kind = get_error_kind
            last_status, last_error, last_error_kind = status, error, error_kind
            if status is not None and status < 500 and status != 429:
                break
            if attempt < retries:
                _sleep_for_retry(attempt, retry_after if status == 429 else None)
    finally:
        if github:
            _GITHUB_SEMAPHORE.release()

    classification = "ok"
    if last_status in FAIL_STATUSES:
        classification = "dead"
    elif last_status is None:
        if github or last_error_kind in CONFIRMED_TRANSPORT_FAILURES:
            classification = "dead"
        else:
            classification = "warn"
    elif last_status == 429 and github:
        classification = "unverified"
    elif last_status in WARN_STATUSES or (last_status is not None and last_status >= 400):
        classification = "warn"
    return {
        "url": url,
        "status": last_status,
        "error": last_error,
        "classification": classification,
    }


def check_urls(urls: Iterable[str], timeout: int, workers: int, retries: int) -> list[dict]:
    results: list[dict] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(check_url, url, timeout, retries) for url in urls]
        for future in concurrent.futures.as_completed(futures):
            results.append(future.result())
    results.sort(key=lambda item: item["url"])
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--readme", default="README.md", type=Path)
    parser.add_argument("--timeout", default=DEFAULT_TIMEOUT, type=int)
    parser.add_argument("--workers", default=DEFAULT_WORKERS, type=int)
    parser.add_argument("--retries", default=DEFAULT_RETRIES, type=int)
    parser.add_argument("--limit", default=0, type=int, help="Check only the first N URLs")
    args = parser.parse_args(argv)

    text = args.readme.read_text(encoding="utf-8")
    urls = extract_urls(text)
    if args.limit:
        urls = urls[: args.limit]

    print(f"Checking {len(urls)} unique URLs from {args.readme}")
    results = check_urls(urls, args.timeout, args.workers, args.retries)

    grouped: dict[str, list[dict]] = defaultdict(list)
    for item in results:
        grouped[item["classification"]].append(item)

    for item in grouped["dead"]:
        print(f"DEAD  {item['status'] or 'ERR'}  {item['url']}")
        if item["error"]:
            print(f"      {item['error']}")
    for item in grouped["unverified"]:
        print(f"UNVERIFIED  {item['status'] or 'ERR'}  {item['url']}")
        if item["error"]:
            print(f"      {item['error']}")
    for item in grouped["warn"]:
        print(f"WARN  {item['status'] or 'ERR'}  {item['url']}")

    print(
        "Summary: "
        f"ok={len(grouped['ok'])} "
        f"warn={len(grouped['warn'])} "
        f"unverified={len(grouped['unverified'])} "
        f"dead={len(grouped['dead'])} "
        f"total={len(results)}"
    )
    return 1 if grouped["dead"] or grouped["unverified"] else 0


if __name__ == "__main__":
    sys.exit(main())
