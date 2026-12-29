# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""`eosim run --expect` is an assertion: an engine that cannot check it must refuse it."""

import pytest
from click.testing import CliRunner

import eosim.cli.main as cli_main
from eosim.engine.native import VirtualMachine


@pytest.fixture
def run(tmp_path, monkeypatch):
    """Run `eosim run board`, whose engine passes without printing anything."""
    board = tmp_path / "platforms" / "board"
    board.mkdir(parents=True)
    monkeypatch.setattr(cli_main, "PLATFORMS_DIR", tmp_path / "platforms")
    monkeypatch.setattr(cli_main.shutil, "which", lambda name: None)
    monkeypatch.chdir(tmp_path)
    vm_runs = []

    def passing_run(self, **kwargs):
        vm_runs.append(kwargs)
        return {"success": True, "reason": "halt", "cycles": 1, "boot_log": ""}

    monkeypatch.setattr(VirtualMachine, "run", passing_run)

    def invoke(engine, *args):
        (board / "platform.yml").write_text(
            f"name: board\narch: arm\nengine: {engine}\n", encoding="utf-8"
        )
        return CliRunner().invoke(cli_main.cli, ["run", "board", *args]), vm_runs

    return invoke


@pytest.mark.parametrize("engine", ["eosim", "renode"])
def test_expect_is_refused_where_it_is_not_checked(run, engine):
    res, vm_runs = run(engine, "--expect", "ALL TESTS PASSED")
    assert f"--expect only applies to QEMU platforms; board uses the {engine} engine" in res.output
    assert "PASSED (" not in res.output
    assert res.exit_code == 2
    assert vm_runs == []


@pytest.mark.parametrize("engine", ["eosim", "renode"])
def test_run_without_expect_is_unchanged(run, engine):
    res, vm_runs = run(engine)
    assert res.exit_code == 0
    assert len(vm_runs) == 1


def test_expect_still_accepted_on_qemu(run):
    res, _ = run("qemu", "--expect", "ALL TESTS PASSED", "--dry-run")
    assert res.exit_code == 0
