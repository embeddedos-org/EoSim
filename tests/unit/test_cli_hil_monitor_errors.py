# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""`eosim hil monitor` reports a failed connection instead of a traceback (#313)."""

from unittest.mock import MagicMock

import pytest
from click.testing import CliRunner

import eosim.integrations.hil_session as hs
from eosim.cli.main import cli
from eosim.integrations.openocd import OpenOCDError


@pytest.fixture
def session(monkeypatch):
    s = MagicMock()
    monkeypatch.setattr(hs, "HILSession", MagicMock(return_value=s))
    return s


def test_missing_openocd_is_reported_not_raised(session):
    session.start.side_effect = OpenOCDError("OpenOCD not found. Install from https://openocd.org/")
    result = CliRunner().invoke(cli, ["hil", "monitor"])
    assert result.exit_code == 1
    assert not isinstance(result.exception, OpenOCDError)
    assert "Connection failed: OpenOCD not found" in result.output
    session.stop.assert_called_once()


def test_failure_while_monitoring_is_reported(session):
    session.read_registers.side_effect = OSError("gdb connection closed")
    result = CliRunner().invoke(cli, ["hil", "monitor"])
    assert result.exit_code == 1
    assert "Connection failed: gdb connection closed" in result.output
    session.stop.assert_called_once()


def test_ctrl_c_still_exits_cleanly(session):
    """Guard: Ctrl+C ends the monitor with exit 0 (passes before and after)."""
    session.read_registers.side_effect = KeyboardInterrupt
    result = CliRunner().invoke(cli, ["hil", "monitor"])
    assert result.exit_code == 0
    assert "Connection failed" not in result.output
    session.stop.assert_called_once()
