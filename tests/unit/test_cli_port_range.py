# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Port options accept only 1-65535 and reject anything else as a usage error (#314)."""

import time
from unittest.mock import MagicMock

import pytest
from click.testing import CliRunner

import eosim.api.server as api_server
import eosim.integrations.gazebo as gazebo
import eosim.integrations.hil_session as hs
import eosim.integrations.xplane as xplane
from eosim.cli.main import cli

COMMANDS = {
    "api": (["api"], "--port"),
    "xplane": (["bridge", "xplane", "connect"], "--port"),
    "gazebo": (["bridge", "gazebo", "connect"], "--port"),
    "hil connect": (["hil", "connect"], "--gdb-port"),
    "hil monitor": (["hil", "monitor"], "--gdb-port"),
}


@pytest.fixture
def fakes(monkeypatch):
    """Replace everything that would bind, connect or touch hardware."""
    made = {
        "api": MagicMock(),
        "xplane": MagicMock(),
        "gazebo": MagicMock(),
        "hil": MagicMock(),
    }
    monkeypatch.setattr(api_server, "EoSimAPIServer", made["api"])
    monkeypatch.setattr(xplane, "XPlaneConnection", made["xplane"])
    monkeypatch.setattr(gazebo, "GazeboConnection", made["gazebo"])
    monkeypatch.setattr(hs, "HILSession", MagicMock(return_value=made["hil"]))
    made["hil"].read_registers.side_effect = KeyboardInterrupt

    def interrupt(_seconds):  # ends `hil connect`'s wait-for-Ctrl+C loop
        raise KeyboardInterrupt

    monkeypatch.setattr(time, "sleep", interrupt)
    return made


@pytest.mark.parametrize("name", COMMANDS)
@pytest.mark.parametrize("port", ["70000", "65536", "0", "-1"])
def test_out_of_range_port_is_a_usage_error(fakes, name, port):
    args, opt = COMMANDS[name]
    result = CliRunner().invoke(cli, args + [opt, port])
    assert result.exit_code == 2, result.output
    assert "Invalid value for '%s'" % opt in result.output
    assert not isinstance(result.exception, OverflowError)
    assert not fakes["api"].called
    assert not fakes["xplane"].called
    assert not fakes["gazebo"].called
    assert not fakes["hil"].start.called


def test_in_range_ports_reach_the_server_and_bridges(fakes):
    """Guard: 1 and 65535 are passed through unchanged (passes before and after)."""
    runner = CliRunner()
    assert runner.invoke(cli, ["api", "--port", "65535"]).exit_code == 0
    assert fakes["api"].call_args.kwargs["port"] == 65535
    assert runner.invoke(cli, ["bridge", "xplane", "connect", "--port", "1"]).exit_code == 0
    assert fakes["xplane"].call_args.kwargs["port"] == 1
    assert runner.invoke(cli, ["bridge", "gazebo", "connect", "--port", "1"]).exit_code == 0
    assert fakes["gazebo"].call_args.kwargs["port"] == 1
    assert runner.invoke(cli, ["hil", "monitor", "--gdb-port", "65535"]).exit_code == 0
    assert fakes["hil"].start.call_args.kwargs["gdb_port"] == 65535
