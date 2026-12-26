# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""`eosim test --junit` writes a JUnit XML report (#308)."""

import os
import xml.etree.ElementTree as ET
from unittest.mock import MagicMock, patch

from click.testing import CliRunner

from eosim.cli.main import cli
from eosim.engine.backend import SimResult

REPORT = os.path.join("out", "reports", "junit.xml")


def _invoke(args, boot_detected):
    engine = MagicMock()
    engine.run.return_value = SimResult(
        success=boot_detected, boot_detected=boot_detected, duration_s=1.0
    )
    runner = CliRunner()
    with runner.isolated_filesystem():
        with patch("eosim.engine.backend.get_engine", return_value=engine):
            result = runner.invoke(cli, args)
        tree = ET.parse(REPORT) if os.path.exists(REPORT) else None
    return result, tree


def test_junit_writes_one_testcase_per_check():
    result, tree = _invoke(["test", "esp32", "--junit"], boot_detected=True)
    assert result.exit_code == 0
    assert tree is not None, "no JUnit XML written"
    suite = tree.getroot()
    assert suite.tag == "testsuite"
    assert suite.get("name") == "esp32"
    assert suite.get("tests") == "2"
    assert suite.get("failures") == "0"
    names = [c.get("name") for c in suite.findall("testcase")]
    # "timeout <= 30s" has a "<", so this also proves the attribute is escaped.
    assert names == ["boot_success", "timeout <= 30s"]
    assert "JUnit XML: " + REPORT in result.output


def test_junit_records_failed_checks():
    result, tree = _invoke(["test", "esp32", "--junit"], boot_detected=False)
    assert result.exit_code == 1
    assert tree is not None, "no JUnit XML written"
    suite = tree.getroot()
    assert suite.get("failures") == "1"
    case = suite.find("testcase[@name='boot_success']")
    assert case.find("failure").get("message") == "boot not detected"
    assert suite.find("testcase[@name='timeout <= 30s']").find("failure") is None


def test_no_junit_writes_nothing():
    """Guard: without --junit no report is written (passes before and after)."""
    result, tree = _invoke(["test", "esp32"], boot_detected=True)
    assert result.exit_code == 0
    assert tree is None


def test_junit_for_platform_without_checks_writes_empty_suite():
    # adi-aducm4050 ships no tests.yml, so the command reports 0/0 and returns
    # before running the engine; CI that asked for --junit still gets a file.
    result, tree = _invoke(["test", "adi-aducm4050", "--junit"], boot_detected=True)
    assert result.exit_code == 0
    assert "Result: 0/0 passed" in result.output
    assert tree is not None, "no JUnit XML written"
    assert tree.getroot().get("tests") == "0"
    assert tree.getroot().findall("testcase") == []
