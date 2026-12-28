# SPDX-License-Identifier: MIT
"""The skin temperature sensor starts at skin temperature."""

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
    return SimulatorFactory.create("wearable_device", FakeVM())


def _run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()
    return sim.state


@pytest.mark.parametrize("seed", range(5))
def test_skin_temperature_does_not_jump_on_the_first_tick(seed):
    sim = _sim(seed)
    start = sim.state["skin_temp"]
    assert start == 33.5
    assert _run(sim, 1)["skin_temp"] == pytest.approx(start, abs=0.2)


def test_the_sensor_agrees_with_the_state_from_the_start():
    sim = _sim()
    assert sim.vm.peripherals["temp0"].read_reg(0x00) == 3350
