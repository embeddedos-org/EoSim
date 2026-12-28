# SPDX-License-Identifier: MIT
"""A gaming scenario starts with its own entities only."""

import random

from eosim.engine.native.simulators import SimulatorFactory


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _sim(seed=0):
    random.seed(seed)
    return SimulatorFactory.create("gaming", FakeVM())


def _run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()
    return sim.state


def test_reloading_a_scenario_does_not_add_entities():
    sim = _sim()
    assert _run(sim, 1, "entity_battle")["entity_count"] == 10
    assert _run(sim, 1, "entity_battle")["entity_count"] == 10


def test_the_next_scenario_does_not_inherit_entities():
    sim = _sim()
    _run(sim, 1, "entity_battle")
    state = _run(sim, 1, "stress_test")
    assert (state["entity_count"], state["active_entities"]) == (100, 100)
    ids = [e["id"] for e in sim.vm.peripherals["entities"].entities]
    assert len(ids) == len(set(ids))


def test_a_scenario_without_entities_has_none():
    sim = _sim()
    _run(sim, 1, "stress_test")
    state = _run(sim, 1, "physics_sandbox")
    assert (state["entity_count"], state["active_entities"]) == (0, 0)


def test_an_unknown_scenario_removes_nothing():
    sim = _sim()
    _run(sim, 1, "entity_battle")
    assert _run(sim, 1, "no_such_scenario")["entity_count"] == 10
