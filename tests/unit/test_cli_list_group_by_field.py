# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""`eosim list --group-by` accepts only the fields it can group by (#307)."""

import pytest
from click.testing import CliRunner

from eosim.cli.main import cli


@pytest.mark.parametrize("field", ["bogus", "vendr"])
def test_unknown_group_by_field_is_a_usage_error(field):
    result = CliRunner().invoke(cli, ["list", "--group-by", field])
    assert result.exit_code == 2
    assert "Invalid value for '--group-by'" in result.output
    assert "(unset)" not in result.output


@pytest.mark.parametrize("field", ["arch", "vendor", "class", "engine", "domain"])
def test_documented_group_by_fields_still_group(field):
    """Guard: every field named in the help still groups (passes before and after)."""
    result = CliRunner().invoke(cli, ["list", "--group-by", field])
    assert result.exit_code == 0
    assert "[%s: " % field in result.output


def test_list_without_group_by_is_ungrouped():
    """Guard: omitting --group-by prints the plain listing (passes before and after)."""
    result = CliRunner().invoke(cli, ["list"])
    assert result.exit_code == 0
    assert "Available platforms" in result.output
