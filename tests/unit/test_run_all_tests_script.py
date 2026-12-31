# SPDX-License-Identifier: MIT
"""run_all_tests.py must run pytest-style tests and report their result."""

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# unittest discovery finds this one, so it reports success for the tree below.
UNITTEST_STYLE = (
    "import unittest\nclass T(unittest.TestCase):\n    def test_ok(self):\n        pass\n"
)
PYTEST_FAIL = "def test_bad():\n    assert False\n"
PYTEST_PASS = "def test_good():\n    pass\n"


def _run(tmp_path, pytest_style):
    shutil.copy(ROOT / "run_all_tests.py", tmp_path)
    for suite in ("", "functional", "performance", "simulation"):
        folder = tmp_path / "tests" / suite
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"test_{suite or 'top'}_unittest.py").write_text(UNITTEST_STYLE, encoding="utf-8")
    (tmp_path / "tests" / "test_pytest_style.py").write_text(pytest_style, encoding="utf-8")
    return subprocess.run(
        [sys.executable, "run_all_tests.py"], cwd=tmp_path, capture_output=True, text=True
    )


def test_a_failing_pytest_test_fails_the_script(tmp_path):
    proc = _run(tmp_path, PYTEST_FAIL)
    assert proc.returncode != 0, proc.stdout
    assert "PASSED" not in proc.stdout.splitlines()[-1]


def test_a_passing_tree_exits_zero_without_a_coverage_claim(tmp_path):
    proc = _run(tmp_path, PYTEST_PASS)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "COVERAGE" not in proc.stdout.upper()
