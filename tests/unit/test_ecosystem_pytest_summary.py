# SPDX-License-Identifier: MIT
"""Only pytest's own summary line decides how many tests passed or failed."""

import pytest

from eosim.integrations import ecosystem as eco


@pytest.fixture
def run(tmp_path):
    def run_repo(test_body, conftest=""):
        (tmp_path / "tests").mkdir()
        (tmp_path / "tests" / "conftest.py").write_text(conftest, encoding="utf-8")
        (tmp_path / "tests" / "test_it.py").write_text(test_body, encoding="utf-8")
        return eco.test_python_repo("repo", str(tmp_path))

    return run_repo


def test_a_count_inside_a_warning_is_not_a_result(run):
    r = run("import warnings\n\ndef test_ok():\n    warnings.warn('2 failed logins, 7 errors')\n")
    assert "2 failed logins" in r.output
    assert (r.status, r.tests_run, r.tests_failed) == (eco.PASS, 1, 0)


def test_long_stderr_does_not_hide_the_summary(run):
    r = run(
        "def test_ok():\n    pass\n",
        "import atexit, sys\natexit.register(lambda: sys.stderr.write('x' * 6000))\n",
    )
    assert (r.status, r.tests_passed) == (eco.PASS, 1)


def test_real_failures_are_counted(run):
    r = run("def test_a():\n    assert 0, '9 passed'\n\ndef test_b():\n    pass\n")
    assert (r.status, r.tests_passed, r.tests_failed) == (eco.FAIL, 1, 1)


@pytest.mark.parametrize(
    "line, counts",
    [
        ("===== 3 failed, 256 passed, 1 error in 2.30s =====", (256, 3, 1)),
        ("12 passed, 2 warnings in 75.30s (0:01:15)", (12, 0, 0)),
        ("4 skipped in 0.02s", None),
    ],
)
def test_summary_line_forms(line, counts):
    assert eco._parse_pytest("log: 5 failed\n" + line + "\n") == counts
