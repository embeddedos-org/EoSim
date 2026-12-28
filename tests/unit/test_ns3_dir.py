# SPDX-License-Identifier: MIT
"""NS3Bridge(ns3_dir=...) must use the driver in that tree (#356)."""

import os
import subprocess

import pytest

import eosim.integrations.ns3 as ns3


@pytest.fixture
def calls(monkeypatch):
    seen = []

    def run(cmd, cwd=None, **kw):
        seen.append((cmd, cwd))
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(ns3.subprocess, "run", run)
    return seen


@pytest.mark.parametrize("relative", [False, True])
def test_ns3_dir_selects_the_driver(calls, tmp_path, monkeypatch, relative):
    monkeypatch.chdir(tmp_path)
    tree = os.path.join(os.getcwd(), "ns-3")
    bridge = ns3.NS3Bridge(ns3_dir="ns-3" if relative else tree)
    assert bridge.run_script("first")["success"] is True
    assert calls == [([os.path.join(tree, "ns3"), "run", "first"], tree)]


def test_without_ns3_dir_the_one_on_path_is_used(calls):
    ns3.NS3Bridge().run_script("first")
    assert calls == [(["ns3", "run", "first"], None)]
