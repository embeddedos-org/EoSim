# SPDX-License-Identifier: MIT
"""Arguments for an ns-3 script must get past the ns3 driver."""

import subprocess

import pytest

import eosim.integrations.ns3 as ns3


@pytest.fixture
def script_args(monkeypatch):
    """What the script would receive, by the driver's rule: only what follows "--"."""
    seen = []

    def run(cmd, **kw):
        own = cmd[: cmd.index("--")] if "--" in cmd else cmd
        unknown = [a for a in own[3:] if a != "--no-build"]
        if unknown:
            err = "Unknown options were given: " + ", ".join(unknown)
            return subprocess.CompletedProcess(cmd, 1, "", err)
        seen.append(cmd[len(own) + 1 :])
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(ns3.subprocess, "run", run)
    return seen


def test_arguments_reach_the_script(script_args):
    result = ns3.NS3Bridge().run_script("first", ["--nPackets=2", "--verbose"])
    assert result == {"success": True, "stdout": "", "stderr": ""}
    assert script_args == [["--nPackets=2", "--verbose"]]


def test_a_separator_given_by_the_caller_is_kept(script_args):
    args = ["--no-build", "--", "--nPackets=2"]
    assert ns3.NS3Bridge().run_script("first", args)["success"] is True
    assert script_args == [["--nPackets=2"]]


def test_no_arguments(script_args):
    assert ns3.NS3Bridge().run_script("first")["success"] is True
    assert script_args == [[]]
