# SPDX-License-Identifier: MIT
"""The load that fault_isolation drops comes back when the scenario ends."""

import random

from eosim.engine.native.simulators import SimulatorFactory


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _sim(seed=0):
    random.seed(seed)
    return SimulatorFactory.create("smart_grid", FakeVM())


def _run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()
    return sim.state


def test_repeating_the_fault_does_not_drain_the_load():
    sim = _sim()
    for _ in range(8):
        assert _run(sim, 30, "fault_isolation")["load_mw"] == 400


def test_leaving_the_scenario_restores_the_feeder():
    sim = _sim()
    assert _run(sim, 30, "fault_isolation")["breakers_open"] == 1
    state = _run(sim, 1, "load_balancing")
    assert (state["load_mw"], state["breakers_open"]) == (500, 0)


def test_leaving_before_the_fault_adds_nothing():
    sim = _sim()
    _run(sim, 3, "fault_isolation")
    assert _run(sim, 1, "load_balancing")["load_mw"] == 500


def test_the_feeder_is_restored_once():
    sim = _sim()
    _run(sim, 30, "fault_isolation")
    _run(sim, 1, "load_balancing")
    assert _run(sim, 1, "load_balancing")["load_mw"] == 500
