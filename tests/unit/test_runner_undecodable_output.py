# SPDX-License-Identifier: MIT
"""Raw bytes in a child's output must not abort the run."""

import os
import subprocess
import sys

import pytest

from eosim.integrations import ecosystem as eco
from eosim.integrations import eos_runner as er

real_run = subprocess.run
CHILD = "import sys; sys.stdout.buffer.write(b'--- PASS: raw \\xff\\x81 1 passed\\n')"


@pytest.fixture(autouse=True)
def noisy_child(monkeypatch):
    """Every tool is a child that prints bytes no UTF-8 text contains."""

    def run(cmd, **kw):
        return real_run([sys.executable, "-c", CHILD], **kw)

    for mod in (eco, er):
        monkeypatch.setattr(mod.subprocess, "run", run)
        monkeypatch.setattr(mod.shutil, "which", lambda name: name)


def test_eos_tests(tmp_path):
    build = tmp_path / "eosim-build"
    build.mkdir()
    exe = build / ("test_uart.exe" if os.name == "nt" else "test_uart")
    exe.write_text("")
    exe.chmod(0o755)
    suite = er.run_eos_tests(str(tmp_path))
    assert [(r.name, r.passed) for r in suite.results] == [("build", True), ("test_uart", True)]
    assert "PASS: raw" in suite.results[1].output


def test_eosuite(tmp_path):
    suite = er.run_eosuite_tests(str(tmp_path))
    assert (suite.passed, suite.failed) == (1, 0)


@pytest.mark.parametrize("kind", ["python", "go", "node", "make"])
def test_ecosystem_runners(tmp_path, kind):
    (tmp_path / "tests").mkdir()
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "Makefile").write_text("test:\n", encoding="utf-8")
    r = eco._RUNNERS[kind]("repo", str(tmp_path))
    assert r.status == eco.PASS
    assert "PASS: raw" in r.output


def test_ecosystem_cmake(tmp_path, monkeypatch):
    monkeypatch.setenv("EOSIM_BUILD_ROOT", str(tmp_path / "cache"))
    r = eco.test_c_repo("repo", str(tmp_path))
    assert r.build_ok is True
    assert "PASS: raw" in r.output
