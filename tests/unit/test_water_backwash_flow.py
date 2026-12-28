# SPDX-License-Identifier: MIT
"""The reverse flow of a backwash ends with it."""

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
    return SimulatorFactory.create("water", FakeVM())


def _run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()
    return sim.state


@pytest.mark.parametrize("scenario", ["filtration_cycle", "chlorination", "leak_detection"])
def test_forward_flow_returns(scenario):
    sim = _sim()
    before = sim.state["flow_rate_lps"]
    assert _run(sim, 10, "backwash")["flow_rate_lps"] == -30
    assert _run(sim, 10, scenario)["flow_rate_lps"] == before


def test_the_tank_does_not_drain_after_a_backwash():
    sim = _sim()
    _run(sim, 10, "backwash")
    level = sim.state["tank_level_pct"]
    assert _run(sim, 1000, "filtration_cycle")["tank_level_pct"] == pytest.approx(level, abs=5)


def test_reloading_backwash_keeps_the_forward_flow():
    sim = _sim()
    before = sim.state["flow_rate_lps"]
    _run(sim, 10, "backwash")
    _run(sim, 10, "backwash")
    assert _run(sim, 1, "filtration_cycle")["flow_rate_lps"] == before
