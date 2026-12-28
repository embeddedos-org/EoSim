# SPDX-License-Identifier: MIT
"""Regression test for #341: the heart rate settles once the athlete is at rest."""

import random

import pytest

from eosim.engine.native.simulators import SimulatorFactory


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _sim(seed=0):
    random.seed(seed)
    return SimulatorFactory.create("sports", FakeVM())


def _run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()
    return sim.state


@pytest.mark.parametrize("seed", range(5))
def test_heart_rate_settles_after_a_sprint(seed):
    sim = _sim(seed)
    assert _run(sim, 100, "sprint_tracking")["heart_rate_bpm"] > 150
    assert _run(sim, 600, "biometric_monitor")["heart_rate_bpm"] < 95


def test_heart_rate_falls_gradually():
    sim = _sim()
    sprint = _run(sim, 100, "sprint_tracking")["heart_rate_bpm"]
    assert _run(sim, 1, "biometric_monitor")["heart_rate_bpm"] > sprint - 10


def test_heart_rate_does_not_settle_while_running():
    sim = _sim()
    _run(sim, 200, "sprint_tracking")
    assert _run(sim, 500)["heart_rate_bpm"] > 180
