# SPDX-License-Identifier: MIT
"""``log_file`` may be a bare file name, meaning the current directory."""

import subprocess

import pytest

from eosim.core.platform import Platform
from eosim.engine import backend
from eosim.engine.backend import QemuEngine, RenodeEngine


@pytest.fixture
def board(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "board.resc").write_text("")
    done = subprocess.CompletedProcess(args=[], returncode=0, stdout="login:", stderr="")
    monkeypatch.setattr(backend.subprocess, "run", lambda *args, **kwargs: done)
    return Platform(name="board", arch="arm", source_dir=str(tmp_path), resc="board.resc")


@pytest.mark.parametrize("engine", [QemuEngine, RenodeEngine])
def test_run_writes_the_log_in_the_current_directory(engine, board, tmp_path, monkeypatch):
    monkeypatch.setattr(backend.shutil, "which", lambda name: "/usr/bin/" + name)
    res = engine.run(board, log_file="run.log")
    assert (res.success, res.log_file) == (True, "run.log")
    assert "login:" in (tmp_path / "run.log").read_text(encoding="utf-8")


def test_qemu_not_installed_writes_the_log_too(board, tmp_path, monkeypatch):
    monkeypatch.setattr(backend.shutil, "which", lambda name: None)
    res = QemuEngine.run(board, log_file="run.log")
    assert (res.success, res.log_file) == (False, "run.log")
    assert "NOT INSTALLED" in (tmp_path / "run.log").read_text(encoding="utf-8")
