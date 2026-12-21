# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""`eosim list --group-by` with a machine-readable --format (#306)."""

import json

import pytest
from click.testing import CliRunner

from eosim.cli.main import cli


@pytest.mark.parametrize("fmt", ["json", "csv"])
def test_group_by_with_machine_format_is_a_usage_error(fmt):
    result = CliRunner().invoke(cli, ["list", "--group-by", "arch", "--format", fmt])
    assert result.exit_code == 2
    assert "--group-by only works with --format table" in result.output
    assert "platforms)" not in result.output


def test_group_by_table_still_groups():
    """Guard: the table format keeps its grouped output (passes before and after)."""
    result = CliRunner().invoke(cli, ["list", "--group-by", "arch", "--format", "table"])
    assert result.exit_code == 0
    assert "[arch: " in result.output


def test_json_without_group_by_is_json():
    """Guard: plain --format json still parses (passes before and after)."""
    result = CliRunner().invoke(cli, ["list", "--format", "json"])
    assert result.exit_code == 0
    assert isinstance(json.loads(result.output), list)
