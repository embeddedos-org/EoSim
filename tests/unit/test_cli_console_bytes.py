# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""`eosim run` keeps the console output of a guest that prints bytes that are not UTF-8."""

import subprocess
import sys

import pytest
from click.testing import CliRunner

import eosim.cli.main as cli_main

GUEST = r"import sys; sys.stdout.buffer.write(b'boot \xff\xfe\x81 done\n')"


@pytest.fixture(params=["qemu", "renode"])
def guest(request, tmp_path, monkeypatch):
    """A platform on each external engine; the engine is a real child process."""
    board = tmp_path / "platforms" / "board"
    board.mkdir(parents=True)
    (board / "platform.yml").write_text(
        f"name: board\narch: arm\nengine: {request.param}\n", encoding="utf-8"
    )
    (board / "sim.resc").write_text("", encoding="utf-8")
    monkeypatch.setattr(cli_main, "PLATFORMS_DIR", tmp_path / "platforms")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(cli_main.shutil, "which", lambda name: "/opt/" + name)
    real_run = subprocess.run
    monkeypatch.setattr(
        cli_main.subprocess,
        "run",
        lambda cmd, **kwargs: real_run([sys.executable, "-c", GUEST], **kwargs),
    )


def test_undecodable_console_bytes_do_not_abort_the_run(guest, tmp_path):
    res = CliRunner().invoke(cli_main.cli, ["run", "board", "--log-dir", str(tmp_path / "logs")])
    assert res.exception is None, repr(res.exception)
    assert "PASSED" in res.output
    log = (tmp_path / "logs" / "board.log").read_text(encoding="utf-8")
    assert "boot " in log
    assert " done" in log
