# SPDX-License-Identifier: MIT
"""GazeboConnection.step() must advance the world, not reset it."""

import argparse
import subprocess

import pytest

import eosim.integrations.gazebo as gz


def gz_world(argv):
    """The options `gz world` declares in gazebo-classic's tools/gz.cc."""
    p = argparse.ArgumentParser(exit_on_error=False)
    p.add_argument("-w", "--world-name")
    p.add_argument("-p", "--pause", type=int)
    p.add_argument("-s", "--step", action="store_true")
    p.add_argument("-m", "--multi-step", type=int)
    p.add_argument("-r", "--reset-all", action="store_true")
    p.add_argument("-t", "--reset-time", action="store_true")
    p.add_argument("-o", "--reset-models", action="store_true")
    return p.parse_known_args(argv)


@pytest.mark.parametrize("steps", [1, 25])
def test_step_asks_for_that_many_iterations_and_no_reset(monkeypatch, steps):
    calls = []

    def run(cmd, **kw):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(gz.subprocess, "run", run)
    gz.GazeboConnection().step(steps)

    ((program, command, *argv),) = calls
    assert (program, command) == ("gz", "world")
    args, unknown = gz_world(argv)
    assert not (args.reset_all or args.reset_time or args.reset_models)
    assert args.multi_step == steps
    assert unknown == []
