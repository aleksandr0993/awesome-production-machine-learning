#!/usr/bin/env python3
"""Fail when awesome-lint reports findings that are not in the baseline."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

FINDING_RE = re.compile(
    r"^\s*([⚠✖])\s+\d+:\d+\s+(.*?)\s+(remark-lint:[\w:-]+|awesome-lint:[\w:-]+)\s*$"
)
DEFAULT_BASELINE = Path("scripts/awesome-lint-baseline.json")
AWESOME_LINT_VERSION = "2.3.0"


def parse_findings(output: str) -> Counter[tuple[str, str, str]]:
    findings: Counter[tuple[str, str, str]] = Counter()
    for line in output.splitlines():
        match = FINDING_RE.match(line)
        if not match:
            continue
        severity, message, rule = match.groups()
        findings[(severity, rule, " ".join(message.split()))] += 1
    return findings


def load_baseline(path: Path) -> Counter[tuple[str, str, str]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    findings: Counter[tuple[str, str, str]] = Counter()
    for item in payload["findings"]:
        key = (item["severity"], item["rule"], item["message"])
        findings[key] += int(item["count"])
    return findings


def dump_baseline(path: Path, findings: Counter[tuple[str, str, str]]) -> None:
    payload = {
        "awesome_lint_version": AWESOME_LINT_VERSION,
        "findings": [
            {
                "severity": severity,
                "rule": rule,
                "message": message,
                "count": count,
            }
            for (severity, rule, message), count in sorted(findings.items())
        ],
    }
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def run_awesome_lint(readme: Path) -> str:
    completed = subprocess.run(
        ["npx", "--yes", f"awesome-lint@{AWESOME_LINT_VERSION}", str(readme)],
        check=False,
        capture_output=True,
        text=True,
    )
    return (completed.stdout or "") + (completed.stderr or "")


def new_findings(
    current: Counter[tuple[str, str, str]],
    baseline: Counter[tuple[str, str, str]],
) -> list[tuple[tuple[str, str, str], int, int]]:
    added: list[tuple[tuple[str, str, str], int, int]] = []
    for key, count in sorted(current.items()):
        previous = baseline.get(key, 0)
        if count > previous:
            added.append((key, previous, count))
    return added


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--readme", default="README.md", type=Path)
    parser.add_argument("--baseline", default=DEFAULT_BASELINE, type=Path)
    parser.add_argument(
        "--write-baseline",
        action="store_true",
        help="Write the current awesome-lint findings to the baseline file",
    )
    parser.add_argument(
        "--lint-output",
        type=Path,
        help="Parse a saved awesome-lint log instead of running the linter",
    )
    args = parser.parse_args(argv)

    output = (
        args.lint_output.read_text(encoding="utf-8")
        if args.lint_output
        else run_awesome_lint(args.readme)
    )
    if not args.lint_output:
        print(output, end="" if output.endswith("\n") else "\n")
    current = parse_findings(output)
    if not current and "Linting" not in output and "awesome-lint" not in output.lower():
        print(output)
        print("Unable to parse awesome-lint output")
        return 1

    if args.write_baseline:
        dump_baseline(args.baseline, current)
        print(f"Wrote {sum(current.values())} baseline findings to {args.baseline}")
        return 0

    if not args.baseline.exists():
        print(f"Missing baseline file: {args.baseline}")
        return 1

    baseline = load_baseline(args.baseline)
    added = new_findings(current, baseline)
    print(
        f"awesome-lint findings: current={sum(current.values())} "
        f"baseline={sum(baseline.values())} new={sum(c - p for _, p, c in added)}"
    )
    if not added:
        print("No new awesome-lint findings")
        return 0

    print("New awesome-lint findings:")
    for (severity, rule, message), previous, count in added:
        print(f"  {severity} {rule}: {message} (baseline {previous}, now {count})")
    return 1


if __name__ == "__main__":
    sys.exit(main())
