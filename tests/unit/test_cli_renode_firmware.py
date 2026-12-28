# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""`eosim run --firmware` must not report a Renode run that never loaded the image."""

import subprocess

import pytest
from click.testing import CliRunner

import eosim.cli.main as cli_main


@pytest.fixture
def board(tmp_path, monkeypatch):
    """An isolated registry with one renode platform, and tmp_path as the cwd."""
    root = tmp_path / "platforms"
    (root / "board").mkdir(parents=True)
    (root / "board" / "platform.yml").write_text(
        "name: board\narch: arm\nengine: renode\n", encoding="utf-8"
    )
    monkeypatch.setattr(cli_main, "PLATFORMS_DIR", root)
    monkeypatch.chdir(tmp_path)
    return root / "board"


@pytest.fixture
def renode_runs(board, monkeypatch):
    """Commands given to a stand-in Renode that always succeeds."""
    (board / "sim.resc").write_text("", encoding="utf-8")
    commands = []

    def fake_run(cmd, **kwargs):
        commands.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(cli_main.subprocess, "run", fake_run)
    monkeypatch.setattr(
        cli_main.shutil, "which", lambda name: "/opt/renode" if name == "renode" else None
    )
    return commands


@pytest.fixture
def firmware(tmp_path):
    path = tmp_path / "fw.elf"
    path.write_bytes(b"\x00" * 16)
    return str(path)


def test_firmware_is_refused_when_renode_would_not_load_it(renode_runs, firmware):
    res = CliRunner().invoke(cli_main.cli, ["run", "board", "--firmware", firmware])
    assert "--firmware is not passed to Renode" in res.output
    assert "PASSED" not in res.output
    assert res.exit_code == 2
    assert renode_runs == []


def test_run_without_firmware_still_starts_renode(renode_runs):
    res = CliRunner().invoke(cli_main.cli, ["run", "board"])
    assert res.exit_code == 0
    assert len(renode_runs) == 1


def test_native_fallback_still_loads_the_firmware(board, firmware, monkeypatch):
    monkeypatch.setattr(cli_main.shutil, "which", lambda name: None)
    res = CliRunner().invoke(cli_main.cli, ["run", "board", "--firmware", firmware])
    assert f"Firmware: {firmware} (16 bytes)" in res.output
