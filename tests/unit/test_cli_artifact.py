# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""`eosim artifact` exports files that exist and lists only those in its manifest."""

import json

import pytest
from click.testing import CliRunner

import eosim.cli.main as cli_main


@pytest.fixture
def artifact(tmp_path, monkeypatch):
    board = tmp_path / "platforms" / "board"
    board.mkdir(parents=True)
    (board / "platform.yml").write_text(
        "name: board\narch: arm\nengine: eosim\n", encoding="utf-8"
    )
    monkeypatch.setattr(cli_main, "PLATFORMS_DIR", tmp_path / "platforms")
    monkeypatch.chdir(tmp_path)
    return lambda *args: CliRunner().invoke(cli_main.cli, ["artifact", *args])


def test_unknown_platform_is_refused(artifact, tmp_path):
    res = artifact("no-such-board")
    assert "Platform not found: no-such-board" in res.output
    assert res.exit_code == 1
    assert not (tmp_path / "out").exists()


def test_nothing_to_export_is_an_error(artifact, tmp_path):
    res = artifact("board")
    assert "Nothing to export" in res.output
    assert res.exit_code == 1
    assert not (tmp_path / "out").exists()


def test_log_of_the_last_run_is_exported_and_listed(artifact, tmp_path):
    run = CliRunner().invoke(cli_main.cli, ["run", "board"])
    log = (tmp_path / "out" / "logs" / "board.log").read_bytes()
    assert log, run.output

    res = artifact("board")

    assert res.exit_code == 0, res.output
    out = tmp_path / "out" / "artifacts"
    manifest = json.loads((out / "board-manifest.json").read_text(encoding="utf-8"))
    assert manifest["artifacts"] == ["board.log"]
    assert (out / "board.log").read_bytes() == log


def test_exporting_into_the_log_directory_works(artifact, tmp_path):
    (tmp_path / "board.log").write_text("boot", encoding="utf-8")
    res = artifact("board", "--log-dir", ".", "--output", ".")
    assert res.exit_code == 0, res.output
    assert (tmp_path / "board.log").read_text(encoding="utf-8") == "boot"
