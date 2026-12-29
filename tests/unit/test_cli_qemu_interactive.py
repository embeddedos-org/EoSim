# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests for #309: --interactive must reach the QEMU command line."""

import pytest
from click.testing import CliRunner

import eosim.cli.main as cli_main


@pytest.fixture
def board(tmp_path, monkeypatch):
    """An isolated registry with one qemu platform, and tmp_path as the cwd."""
    root = tmp_path / "platforms"
    (root / "board").mkdir(parents=True)
    (root / "board" / "platform.yml").write_text(
        "name: board\narch: arm\nengine: qemu\n", encoding="utf-8"
    )
    monkeypatch.setattr(cli_main, "PLATFORMS_DIR", root)
    monkeypatch.chdir(tmp_path)
    return root / "board"


def qemu_command(*args):
    """The words of the command `eosim run board --dry-run` prints."""
    res = CliRunner().invoke(cli_main.cli, ["run", "board", "--dry-run", *args])
    assert res.exit_code == 0, res.output
    line = next(ln for ln in res.output.splitlines() if ln.startswith("Running: "))
    return line.split()[1:]


def test_interactive_only_drops_nographic(board):
    headless = qemu_command("--headless")
    assert "-nographic" in headless
    assert qemu_command("--interactive") == [w for w in headless if w != "-nographic"]


def test_headless_is_the_default(board):
    assert qemu_command() == qemu_command("--headless")
