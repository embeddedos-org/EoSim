# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""`eosim simulator run --ticks` must be at least 1 (#316)."""

import random

import pytest
from click.testing import CliRunner

from eosim.cli.main import cli


@pytest.mark.parametrize("ticks", ["-5", "0"])
def test_non_positive_ticks_is_a_usage_error(ticks):
    result = CliRunner().invoke(cli, ["simulator", "run", "drone", "--ticks", ticks])
    assert result.exit_code == 2
    assert "Invalid value for '--ticks'" in result.output
    assert "Final state" not in result.output


def test_one_tick_runs():
    """Guard: the smallest valid count still runs and reports (passes before and after)."""
    random.seed(0)
    result = CliRunner().invoke(cli, ["simulator", "run", "drone", "--ticks", "1"])
    assert result.exit_code == 0
    assert "Running 1 ticks..." in result.output
    assert "Tick 1:" in result.output
    assert "Final state:" in result.output
