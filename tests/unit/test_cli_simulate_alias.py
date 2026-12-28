# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""`eosim simulate PLATFORM` is documented as an alias of `eosim run PLATFORM`."""

import pytest
from click.testing import CliRunner

import eosim.cli.main as cli_main


@pytest.fixture
def invoke(tmp_path, monkeypatch):
    for name, engine in (("native", "eosim"), ("virt", "qemu")):
        (tmp_path / "platforms" / name).mkdir(parents=True)
        (tmp_path / "platforms" / name / "platform.yml").write_text(
            f"name: {name}\narch: arm\nengine: {engine}\n", encoding="utf-8"
        )
    (tmp_path / "fw.bin").write_bytes((0xE7FFDEFE).to_bytes(4, "little"))  # UDF: halts
    monkeypatch.setattr(cli_main, "PLATFORMS_DIR", tmp_path / "platforms")
    monkeypatch.setattr(cli_main.shutil, "which", lambda name: None)
    monkeypatch.setenv("IDF_TOOLS_PATH", str(tmp_path / "no-tools"))
    monkeypatch.chdir(tmp_path)
    return lambda *args: CliRunner().invoke(cli_main.cli, list(args))


@pytest.mark.parametrize(
    "args",
    [
        ["native"],
        ["native", "--firmware", "fw.bin"],
        ["native", "--firmware", "fw.bin", "--timeout", "5", "--log-dir", "logs"],
        ["virt", "--dry-run"],
        ["virt", "--dry-run", "--expect", "ok"],
        ["native", "--dry-run"],
        ["unknown"],
    ],
)
def test_simulate_does_what_run_does(invoke, args):
    run, alias = invoke("run", *args), invoke("simulate", *args)
    assert (alias.exit_code, alias.output) == (run.exit_code, run.output)


def test_firmware_is_executed(invoke):
    res = invoke("simulate", "native", "--firmware", "fw.bin")
    assert res.exit_code == 0
    assert "PASSED" in res.output


def test_platform_option_still_works(invoke):
    assert invoke("simulate", "--platform", "native").output == invoke("run", "native").output


def test_platform_is_required_and_unambiguous(invoke):
    assert invoke("simulate").exit_code == 2
    res = invoke("simulate", "native", "--platform", "virt")
    assert res.exit_code == 2
    assert "two platforms given" in res.output
