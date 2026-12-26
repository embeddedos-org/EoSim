# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""`eosim eos build/test --source` must name an EoS tree before anything is built (#311)."""

import os
from unittest.mock import patch

import pytest
from click.testing import CliRunner

from eosim.cli.main import cli
from eosim.integrations.eos_runner import EosTestSuite

COMMANDS = [["eos", "build"], ["eos", "test"]]


def _invoke(args):
    with (
        patch("eosim.integrations.eos_runner.build_eos", return_value=(True, "")) as build,
        patch(
            "eosim.integrations.eos_runner.run_eos_tests",
            return_value=EosTestSuite(platform="eos-native"),
        ) as run_tests,
    ):
        result = CliRunner().invoke(cli, args)
    return result, build.called or run_tests.called


@pytest.mark.parametrize("cmd", COMMANDS)
def test_missing_source_is_a_usage_error_and_creates_nothing(cmd, tmp_path):
    typo = tmp_path / "typo"
    result, built = _invoke(cmd + ["--source", str(typo)])
    assert result.exit_code == 2
    assert "Invalid value for '--source'" in result.output
    assert not built
    assert not typo.exists()


@pytest.mark.parametrize("cmd", COMMANDS)
def test_directory_without_cmakelists_is_refused(cmd, tmp_path):
    result, built = _invoke(cmd + ["--source", str(tmp_path)])
    assert result.exit_code == 1
    assert "no CMakeLists.txt" in result.output
    assert not built
    assert os.listdir(tmp_path) == []


@pytest.mark.parametrize("cmd", COMMANDS)
def test_eos_tree_is_built(cmd, tmp_path):
    """Guard: a directory with CMakeLists.txt still reaches the build (passes before and after)."""
    (tmp_path / "CMakeLists.txt").write_text("project(eos)\n")
    result, built = _invoke(cmd + ["--source", str(tmp_path)])
    assert result.exit_code == 0
    assert built
