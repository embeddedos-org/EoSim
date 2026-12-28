# SPDX-License-Identifier: MIT
"""A build without tests is not a passed test run (#354)."""

import pytest
from click.testing import CliRunner

from eosim.cli.main import cli
from eosim.integrations import eos_runner as er


@pytest.fixture
def source(tmp_path, monkeypatch):
    """A source tree whose build succeeds and leaves only a library behind."""
    build = tmp_path / "eosim-build"
    build.mkdir()
    (build / "libeos.a").touch()
    monkeypatch.setattr(er, "build_eos", lambda s, b, tests: (True, ""))
    return tmp_path


def test_no_executables_is_a_failed_result(source):
    suite = er.run_eos_tests(str(source))
    assert (suite.total, suite.passed, suite.failed) == (2, 1, 1)
    assert suite.results[-1].passed is False
    assert "no test_* executables found" in suite.results[-1].output


def test_cli_exits_nonzero(source):
    res = CliRunner().invoke(cli, ["eos", "test", "--source", str(source)])
    assert res.exit_code == 1
    assert "[FAIL] tests" in res.output
