# SPDX-License-Identifier: MIT
"""A Go repo that does not compile is broken, not untested (#360)."""

import subprocess

import pytest

from eosim.integrations import ecosystem as eco


@pytest.fixture
def go(monkeypatch, tmp_path):
    def run_with(rc, stdout, stderr):
        monkeypatch.setattr(eco.shutil, "which", lambda name: name)
        monkeypatch.setattr(
            eco.subprocess,
            "run",
            lambda cmd, **kw: subprocess.CompletedProcess(cmd, rc, stdout, stderr),
        )
        return eco.test_go_repo("fw", str(tmp_path))

    return run_with


def test_compile_error_is_a_failure(go):
    r = go(
        1,
        "FAIL\texample.com/fw/driver [build failed]\nFAIL\n",
        "# example.com/fw/driver\ndriver/uart.go:12:2: undefined: baudRate\n",
    )
    assert (r.status, r.reason, r.build_ok) == (eco.FAIL, "go test exit 1", False)
    assert "undefined: baudRate" in r.output


@pytest.mark.parametrize(
    "rc, stdout, stderr",
    [
        (0, "?   \texample.com/fw\t[no test files]\n", ""),
        (1, "", 'go: warning: "./..." matched no packages\nno packages to test\n'),
    ],
)
def test_nothing_to_test_is_still_a_skip(go, rc, stdout, stderr):
    assert go(rc, stdout, stderr).status == eco.SKIP
