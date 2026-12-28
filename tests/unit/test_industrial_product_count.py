# SPDX-License-Identifier: MIT
"""A product at the sensor is counted once, not on every tick."""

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


def test_one_product_counts_once():
    sim = _sim()
    sim.vm.peripherals["prox0"].set_value(50)
    assert _run(sim, 100)["product_count"] == 1


def test_each_arrival_counts():
    sim = _sim()
    prox = sim.vm.peripherals["prox0"]
    for _ in range(3):
        prox.set_value(50)
        _run(sim, 5)
        prox.set_value(400)
        _run(sim, 5)
    assert sim.state["product_count"] == 3
    assert sim.vm.peripherals["modbus0"].registers[2] == 3


def test_reset_forgets_the_product():
    sim = _sim()
    prox = sim.vm.peripherals["prox0"]
    prox.set_value(50)
    _run(sim, 5)
    sim.reset()
    sim.setup()
    sim.vm.peripherals["prox0"].set_value(50)
    assert _run(sim, 5)["product_count"] == 1
