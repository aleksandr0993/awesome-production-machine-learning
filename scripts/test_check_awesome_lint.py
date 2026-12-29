#!/usr/bin/env python3
"""Unit tests for awesome-lint baseline comparison."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts import check_awesome_lint


SAMPLE_OUTPUT = """
  ⚠   72:137  Text "python" should be written as "Python" (if referring to the technology)                                                           remark-lint:awesome-spell-check
  ✖   15:3    Unexpected unaligned cell, expected aligned pipes, add 80 spaces                                                                       remark-lint:table-pipe-alignment
"""


class ParseFindingsTest(unittest.TestCase):
    def test_parses_warnings_and_errors_without_line_numbers(self) -> None:
        findings = check_awesome_lint.parse_findings(SAMPLE_OUTPUT)
        self.assertEqual(sum(findings.values()), 2)
        self.assertTrue(
            any(rule == "remark-lint:awesome-spell-check" for _, rule, _ in findings)
        )


class BaselineCompareTest(unittest.TestCase):
    def test_new_finding_fails(self) -> None:
        current = check_awesome_lint.parse_findings(
            SAMPLE_OUTPUT
            + '  ✖  800:3    List item description must end with proper punctuation  remark-lint:awesome-list-item\n'
        )
        baseline = check_awesome_lint.parse_findings(SAMPLE_OUTPUT)
        added = check_awesome_lint.new_findings(current, baseline)
        self.assertEqual(len(added), 1)

    def test_shifted_line_numbers_do_not_count_as_new(self) -> None:
        shifted = SAMPLE_OUTPUT.replace("72:137", "90:137").replace("15:3", "20:3")
        current = check_awesome_lint.parse_findings(shifted)
        baseline = check_awesome_lint.parse_findings(SAMPLE_OUTPUT)
        self.assertEqual(check_awesome_lint.new_findings(current, baseline), [])

    def test_cli_fails_on_new_finding(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            baseline = tmp_path / "baseline.json"
            lint_output = tmp_path / "lint.txt"
            check_awesome_lint.dump_baseline(
                baseline, check_awesome_lint.parse_findings(SAMPLE_OUTPUT)
            )
            lint_output.write_text(
                SAMPLE_OUTPUT
                + '  ✖  12:3    List item description must end with proper punctuation  remark-lint:awesome-list-item\n',
                encoding="utf-8",
            )
            code = check_awesome_lint.main(
                [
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
