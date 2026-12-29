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
    r"^\s*([⚠✖])\s+(\d+):\d+\s+(.*?)\s+(remark-lint:[\w:-]+|awesome-lint:[\w:-]+)\s*$"
)
WARNINGS_RE = re.compile(r"^\s*(\d+)\s+warnings?\s*$", re.MULTILINE)
ERRORS_RE = re.compile(r"^\s*(\d+)\s+errors?\s*$", re.MULTILINE)
DEFAULT_BASELINE = Path("scripts/awesome-lint-baseline.json")
AWESOME_LINT_VERSION = "2.3.0"
LINTER_BIN = Path("node_modules/.bin/awesome-lint")
FindingKey = tuple[str, str, str, str]


def line_snippet(readme_text: str, line_number: int) -> str:
    lines = readme_text.splitlines()
    if 1 <= line_number <= len(lines):
        return " ".join(lines[line_number - 1].split())
    return ""


def parse_findings(output: str, readme_text: str = "") -> Counter[FindingKey]:
    findings: Counter[FindingKey] = Counter()
    for line in output.splitlines():
        match = FINDING_RE.match(line)
        if not match:
            continue
        severity, line_number, message, rule = match.groups()
        findings[
            (
                severity,
                rule,
                " ".join(message.split()),
                line_snippet(readme_text, int(line_number)),
            )
        ] += 1
    return findings


def parse_summary(output: str) -> tuple[int, int] | None:
    warnings = WARNINGS_RE.search(output)
    errors = ERRORS_RE.search(output)
    if warnings is None and errors is None:
        if re.search(r"^\s*✖?\s*Linting\s*$", output, re.MULTILINE) and "error" not in output.lower():
            return (0, 0)
        return None
    return (
        int(warnings.group(1)) if warnings else 0,
        int(errors.group(1)) if errors else 0,
    )


def load_baseline(path: Path) -> Counter[FindingKey]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    findings: Counter[FindingKey] = Counter()
    for item in payload["findings"]:
        key = (
            item["severity"],
            item["rule"],
            item["message"],
            item.get("snippet", ""),
        )
        findings[key] += int(item["count"])
    return findings


def dump_baseline(path: Path, findings: Counter[FindingKey]) -> None:
    payload = {
        "awesome_lint_version": AWESOME_LINT_VERSION,
        "findings": [
            {
                "severity": severity,
                "rule": rule,
                "message": message,
                "snippet": snippet,
                "count": count,
            }
            for (severity, rule, message, snippet), count in sorted(findings.items())
        ],
    }
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def run_awesome_lint(readme: Path) -> subprocess.CompletedProcess[str]:
    if not LINTER_BIN.exists():
        raise FileNotFoundError(
            f"Missing {LINTER_BIN}. Install the pinned linter with `npm ci`."
        )
    return subprocess.run(
        [str(LINTER_BIN), str(readme)],
        check=False,
        capture_output=True,
        text=True,
    )


def new_findings(
    current: Counter[FindingKey],
    baseline: Counter[FindingKey],
) -> list[tuple[FindingKey, int, int]]:
    added: list[tuple[FindingKey, int, int]] = []
    for key, count in sorted(current.items()):
        previous = baseline.get(key, 0)
        if count > previous:
            added.append((key, previous, count))
    return added


def validate_lint_run(output: str, current: Counter[FindingKey], returncode: int | None) -> str | None:
    if returncode not in (None, 0, 1):
        return f"awesome-lint exited with unexpected status {returncode}"
    summary = parse_summary(output)
    if summary is None and returncode in (None, 0) and sum(current.values()) == 0 and "Linting" in output:
        summary = (0, 0)
    if summary is None:
        return "Unable to parse awesome-lint summary; the linter did not complete"
    reported = summary[0] + summary[1]
    parsed = sum(current.values())
    if parsed != reported:
        return (
            "awesome-lint parse mismatch: "
            f"parsed={parsed} reported={reported} "
            f"(warnings={summary[0]} errors={summary[1]})"
        )
    if returncode == 0 and summary[1] > 0:
        return "awesome-lint reported errors but exited 0"
    if returncode == 1 and reported == 0:
        return "awesome-lint exited 1 without reporting findings"
    return None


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

    returncode: int | None = None
    if args.lint_output:
        output = args.lint_output.read_text(encoding="utf-8")
    else:
        try:
            completed = run_awesome_lint(args.readme)
        except FileNotFoundError as exc:
            print(exc)
            return 1
        output = (completed.stdout or "") + (completed.stderr or "")
        returncode = completed.returncode
        print(output, end="" if output.endswith("\n") else "\n")

    readme_text = args.readme.read_text(encoding="utf-8")
    current = parse_findings(output, readme_text)
    problem = validate_lint_run(output, current, returncode)
    if problem:
        if args.lint_output:
            print(output)
        print(problem)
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
    for (severity, rule, message, snippet), previous, count in added:
        location = f" [{snippet[:80]}]" if snippet else ""
        print(
            f"  {severity} {rule}: {message}{location} "
            f"(baseline {previous}, now {count})"
        )
    return 1


if __name__ == "__main__":
    sys.exit(main())
