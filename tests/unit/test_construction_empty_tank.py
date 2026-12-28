# SPDX-License-Identifier: MIT
"""An engine with an empty tank stops."""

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
    return SimulatorFactory.create("construction", FakeVM())


def _run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()
    return sim.state


@pytest.mark.parametrize("scenario", ["crane_lift", "excavation", "concrete_pour", "pile_driving"])
def test_the_engine_stops_when_the_fuel_is_gone(scenario):
    sim = _sim()
    assert _run(sim, 5, scenario)["engine_rpm"] > 0
    sim.state["fuel_level_pct"] = 0.004  # less than one tick's worth
    state = _run(sim, 5)
    assert state["fuel_level_pct"] == 0
    assert state["engine_rpm"] == 0


def test_an_unpowered_excavator_does_not_dig():
    sim = _sim()
    _run(sim, 5, "excavation")
    sim.state["fuel_level_pct"] = 0
    sim.state["bucket_pos_m"] = 0
    assert _run(sim, 80)["bucket_pos_m"] == 0


def test_the_engine_runs_again_after_refuelling():
    sim = _sim()
    sim.state["fuel_level_pct"] = 0
    assert _run(sim, 5, "crane_lift")["engine_rpm"] == 0
    sim.state["fuel_level_pct"] = 50.0
    assert _run(sim, 1)["engine_rpm"] == 1800
