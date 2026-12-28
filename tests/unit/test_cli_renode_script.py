# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""`eosim run` on a Renode platform: the .resc script is found, or its absence reported."""

import subprocess

import pytest
from click.testing import CliRunner

import eosim.cli.main as cli_main


@pytest.fixture
def renode(tmp_path, monkeypatch):
    """Platform "board-linux" in directory board/, and a stand-in Renode."""
    board = tmp_path / "platforms" / "board"
    board.mkdir(parents=True)
    (board / "platform.yml").write_text(
        "name: board-linux\narch: arm64\nengine: renode\nresc: boot.resc\n", encoding="utf-8"
    )
    monkeypatch.setattr(cli_main, "PLATFORMS_DIR", tmp_path / "platforms")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(cli_main.shutil, "which", lambda name: "/opt/" + name)
    commands = []

    def fake_run(cmd, **kwargs):
        commands.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(cli_main.subprocess, "run", fake_run)
    return board, commands


@pytest.mark.parametrize("command", [["run", "board-linux"], ["simulate", "--platform", "board-linux"]])
def test_script_is_taken_from_the_platform_directory(renode, command):
    board, commands = renode
    (board / "boot.resc").write_text("", encoding="utf-8")
    res = CliRunner().invoke(cli_main.cli, command)
    assert res.exit_code == 0, res.output
    assert str(board / "boot.resc") in commands[0]


def test_missing_script_is_reported_and_renode_not_started(renode):
    board, commands = renode
    res = CliRunner().invoke(cli_main.cli, ["run", "board-linux"])
    assert f"Renode script not found: {board / 'boot.resc'}" in res.output
    assert "PASSED" not in res.output
    assert res.exit_code == 2
    assert commands == []
