# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""`python -m eosim.cli.main` registers every command before running the CLI (#315)."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _run_module(module, *args):
    env = dict(os.environ, PYTHONPATH=str(ROOT))
    return subprocess.run(
        [sys.executable, "-m", module, *args],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )


def _commands(help_text):
    lines = help_text.split("Commands:", 1)[1].splitlines()
    return {line.split()[0] for line in lines if line.startswith("  ") and line.split()}


@pytest.mark.parametrize("command", ["api", "simulator"])
def test_late_registered_commands_exist_when_run_as_module(command):
    res = _run_module("eosim.cli.main", command, "--help")
    assert res.returncode == 0, res.stderr
    assert "No such command" not in res.stderr


def test_module_and_package_entry_points_list_the_same_commands():
    direct = _run_module("eosim.cli.main", "--help")
    package = _run_module("eosim", "--help")
    assert direct.returncode == 0 and package.returncode == 0
    assert _commands(direct.stdout) == _commands(package.stdout)
