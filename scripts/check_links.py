#!/usr/bin/env python3
"""Check HTTP(S) links in README.md and fail on confirmed dead URLs.

Exit codes:
  0 — no confirmed dead links
  1 — one or more confirmed dead links (404/410/451 or GitHub 404)
"""

from __future__ import annotations

import argparse
import concurrent.futures
import re
import ssl
import sys
import time
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path
from typing import Iterable
from urllib.parse import urlparse

URL_RE = re.compile(r"\((https?://[^)\s]+)\)")
USER_AGENT = (
    "awesome-production-machine-learning-link-check/1.0 "
    "(+https://github.com/EthicalML/awesome-production-machine-learning)"
)
FAIL_STATUSES = {400, 404, 410, 451}
WARN_STATUSES = {401, 403, 405, 429, 500, 502, 503, 504}
DEFAULT_TIMEOUT = 15
DEFAULT_WORKERS = 12
DEFAULT_RETRIES = 2


def extract_urls(text: str) -> list[str]:
    seen: set[str] = set()
    urls: list[str] = []
    for raw in URL_RE.findall(text):
        url = raw.rstrip(".,;")
        if url not in seen:
            seen.add(url)
            urls.append(url)
    return urls


def request_status(url: str, timeout: int, method: str) -> tuple[int | None, str | None]:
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
            return int(response.status), None
    except urllib.error.HTTPError as exc:
        return int(exc.code), str(exc)
    except Exception as exc:  # noqa: BLE001 — surface any transport error to the caller
        return None, str(exc)[:200]


def check_url(url: str, timeout: int, retries: int) -> dict:
    last_error = None
    last_status = None
    for attempt in range(retries + 1):
        status, error = request_status(url, timeout, "HEAD")
        # Some hosts mishandle HEAD and return 404/405 while GET succeeds.
        if status in {400, 403, 404, 405, 410} or status is None:
            get_status, get_error = request_status(url, timeout, "GET")
            if get_status is not None:
                status, error = get_status, get_error
            elif error is None:
                error = get_error
        last_status, last_error = status, error
        if status is not None and status < 500 and status != 429:
            break
        if attempt < retries:
            time.sleep(0.5 * (attempt + 1))
    host = urlparse(url).netloc.lower()
    classification = "ok"
    if last_status in FAIL_STATUSES:
        classification = "dead"
    elif last_status is None:
        classification = "dead" if "github.com" in host else "warn"
    elif last_status in WARN_STATUSES or last_status >= 400:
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
    for item in grouped["warn"]:
        print(f"WARN  {item['status'] or 'ERR'}  {item['url']}")

    print(
        "Summary: "
        f"ok={len(grouped['ok'])} "
        f"warn={len(grouped['warn'])} "
        f"dead={len(grouped['dead'])} "
        f"total={len(results)}"
    )
    return 1 if grouped["dead"] else 0


if __name__ == "__main__":
    sys.exit(main())
