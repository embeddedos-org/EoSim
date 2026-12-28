# SPDX-License-Identifier: MIT
"""A finished batch does not mark the next one complete or leave the valve open."""

import random

from eosim.engine.native.simulators import SimulatorFactory


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _sim(seed=0):
    random.seed(seed)
    return SimulatorFactory.create("industrial_plc", FakeVM())


def _run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()
    return sim.state


def _finished_batch():
    sim = _sim()
    assert _run(sim, 400, "batch_mixing")["batch_complete"] is True
    return sim


def test_a_new_batch_starts_incomplete():
    sim = _finished_batch()
    sim.vm.peripherals["temp0"].set_value(22)
    assert _run(sim, 1, "batch_mixing")["batch_complete"] is False
    assert _run(sim, 400)["batch_complete"] is True


def test_leaving_the_batch_closes_its_valve():
    sim = _sim()
    assert _run(sim, 5, "batch_mixing")["pid_output"] == 100
    state = _run(sim, 5, "conveyor_sorting")
    assert state["pid_output"] == 0
    assert state["batch_complete"] is False
    assert sim.vm.peripherals["valve0"].positions[0] == 0


def test_a_valve_opened_by_the_caller_is_kept():
    sim = _sim()
    sim.vm.peripherals["valve0"].positions[0] = 40.0
    _run(sim, 5, "conveyor_sorting")
    assert sim.vm.peripherals["valve0"].positions[0] == 40.0
