#!/usr/bin/env python3
"""Unit tests for awesome-lint baseline comparison."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts import check_awesome_lint


SAMPLE_README = "\n".join(
    [
        "# Awesome Production Machine Learning",
        "",
        "Intro",
        "",
        *[f"line {i}" for i in range(5, 15)],
        "| a|b|c|",
        *[f"line {i}" for i in range(16, 72)],
        '* [Tool](https://example.com) - uses python.',
    ]
)

SAMPLE_OUTPUT = """
  ⚠   72:137  Text "python" should be written as "Python" (if referring to the technology)                                                           remark-lint:awesome-spell-check
  ✖   15:3    Unexpected unaligned cell, expected aligned pipes, add 80 spaces                                                                       remark-lint:table-pipe-alignment

  1 warnings
  1 errors
"""

DASH_README = """
* [Old](https://example.com/old) Old item missing a dash.
* [Keep](https://example.com/keep) - A kept item.
"""

DASH_OUTPUT = """
  ✖  2:3    List item link and description must be separated with a dash  remark-lint:awesome-list-item

  0 warnings
  1 errors
"""


class ParseFindingsTest(unittest.TestCase):
    def test_parses_warnings_and_errors_without_line_numbers(self) -> None:
        findings = check_awesome_lint.parse_findings(SAMPLE_OUTPUT, SAMPLE_README)
        self.assertEqual(sum(findings.values()), 2)
        self.assertTrue(
            any(rule == "remark-lint:awesome-spell-check" for _, rule, _, _ in findings)
        )
        self.assertTrue(
            any("uses python" in snippet for *_, snippet in findings)
        )


class SummaryValidationTest(unittest.TestCase):
    def test_npm_failure_is_rejected(self) -> None:
        output = (
            "npm error code E404\n"
            "npm error 404 Not Found - GET https://registry.npmjs.org/awesome-lint\n"
            "npm error 404  'awesome-lint@2.3.0' is not in this registry.\n"
        )
        current = check_awesome_lint.parse_findings(output, SAMPLE_README)
        problem = check_awesome_lint.validate_lint_run(output, current, 1)
        self.assertIsNotNone(problem)

    def test_parse_mismatch_is_rejected(self) -> None:
        output = SAMPLE_OUTPUT + "  ✖  12:3    Extra finding  remark-lint:awesome-list-item\n"
        current = check_awesome_lint.parse_findings(output, SAMPLE_README)
        problem = check_awesome_lint.validate_lint_run(output, current, 1)
        self.assertIsNotNone(problem)

    def test_cli_fails_when_linter_output_is_unusable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            readme = tmp_path / "README.md"
            baseline = tmp_path / "baseline.json"
            lint_output = tmp_path / "lint.txt"
            readme.write_text(SAMPLE_README, encoding="utf-8")
            check_awesome_lint.dump_baseline(
                baseline, check_awesome_lint.parse_findings(SAMPLE_OUTPUT, SAMPLE_README)
            )
            lint_output.write_text(
                "npm error 404 'awesome-lint@2.3.0' is not in this registry.\n",
                encoding="utf-8",
            )
            code = check_awesome_lint.main(
                [
                    "--readme",
                    str(readme),
                    "--baseline",
                    str(baseline),
                    "--lint-output",
                    str(lint_output),
                ]
            )
            self.assertEqual(code, 1)


class BaselineCompareTest(unittest.TestCase):
    def test_new_finding_fails(self) -> None:
        current = check_awesome_lint.parse_findings(
            SAMPLE_OUTPUT
            + "  ✖  800:3    List item description must end with proper punctuation  remark-lint:awesome-list-item\n",
            SAMPLE_README,
        )
        baseline = check_awesome_lint.parse_findings(SAMPLE_OUTPUT, SAMPLE_README)
        added = check_awesome_lint.new_findings(current, baseline)
        self.assertEqual(len(added), 1)

    def test_shifted_line_numbers_do_not_count_as_new(self) -> None:
        shifted_readme = "inserted\n" + SAMPLE_README
        shifted = SAMPLE_OUTPUT.replace("72:137", "73:137").replace("15:3", "16:3")
        current = check_awesome_lint.parse_findings(shifted, shifted_readme)
        baseline = check_awesome_lint.parse_findings(SAMPLE_OUTPUT, SAMPLE_README)
        self.assertEqual(check_awesome_lint.new_findings(current, baseline), [])

    def test_replaced_finding_with_same_message_fails(self) -> None:
        baseline = check_awesome_lint.parse_findings(DASH_OUTPUT, DASH_README)
        swapped_readme = """
* [Old](https://example.com/old) - Old item now has a dash.
* [New](https://example.com/new) New item missing a dash.
"""
        swapped_output = """
  ✖  3:3    List item link and description must be separated with a dash  remark-lint:awesome-list-item

  0 warnings
  1 errors
"""
        current = check_awesome_lint.parse_findings(swapped_output, swapped_readme)
        added = check_awesome_lint.new_findings(current, baseline)
        self.assertEqual(len(added), 1)

    def test_cli_fails_on_new_finding(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            readme = tmp_path / "README.md"
            baseline = tmp_path / "baseline.json"
            lint_output = tmp_path / "lint.txt"
            readme.write_text(SAMPLE_README, encoding="utf-8")
            check_awesome_lint.dump_baseline(
                baseline, check_awesome_lint.parse_findings(SAMPLE_OUTPUT, SAMPLE_README)
            )
            lint_output.write_text(
                SAMPLE_OUTPUT.replace("  1 errors", "  2 errors")
                + "  ✖  12:3    List item description must end with proper punctuation  remark-lint:awesome-list-item\n",
                encoding="utf-8",
            )
            code = check_awesome_lint.main(
                [
                    "--readme",
                    str(readme),
                    "--baseline",
                    str(baseline),
                    "--lint-output",
                    str(lint_output),
                ]
            )
            self.assertEqual(code, 1)
            payload = json.loads(baseline.read_text(encoding="utf-8"))
            self.assertEqual(len(payload["findings"]), 2)


if __name__ == "__main__":
    unittest.main()
