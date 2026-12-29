# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests for #310: a platform's tests.yml is not itself a platform."""

import pytest
from click.testing import CliRunner

import eosim.cli.main as cli_main


@pytest.fixture
def registry(tmp_path, monkeypatch):
    board = tmp_path / "platforms" / "board"
    board.mkdir(parents=True)
    (board / "platform.yml").write_text(
        "name: board\narch: arc\nengine: eosim\n", encoding="utf-8"
    )
    (board / "variant.yml").write_text(
        "name: board-variant\narch: arm\nengine: eosim\n", encoding="utf-8"
    )
    (board / "tests.yml").write_text(
        "name: board-test\nplatform: board\nchecks:\n  - type: boot_success\n", encoding="utf-8"
    )
    monkeypatch.setattr(cli_main, "PLATFORMS_DIR", tmp_path / "platforms")
    monkeypatch.chdir(tmp_path)


@pytest.mark.parametrize("command", ["info", "run", "test"])
def test_test_definition_name_is_not_found(registry, command):
    res = CliRunner().invoke(cli_main.cli, [command, "board-test"])
    assert res.exit_code == 1
    assert "Platform not found: board-test" in res.output


@pytest.mark.parametrize("name", ["board", "board-variant"])
def test_platform_files_are_still_found(registry, name):
    res = CliRunner().invoke(cli_main.cli, ["info", name])
    assert res.exit_code == 0
    assert f"name: {name}" in res.output.splitlines()


def test_no_shipped_test_definition_resolves():
    names = [p.parent.name + "-test" for p in cli_main.PLATFORMS_DIR.glob("*/tests.yml")]
    assert names, "the packaged registry has no tests.yml"
    assert cli_main._find_platform(names[0]) == (None, None)
