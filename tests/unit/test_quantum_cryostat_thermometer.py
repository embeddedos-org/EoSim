# SPDX-License-Identifier: MIT
"""Regression test for #465: the cryostat thermometer reads the cryostat."""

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
    return SimulatorFactory.create("quantum", FakeVM())


def _run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()
    return sim.state


@pytest.mark.parametrize("seed", range(3))
def test_register_equals_the_state(seed):
    sim = _sim(seed)
    sensor = sim.vm.peripherals["temp_cryo"]
    for _ in range(500):
        state = _run(sim, 1)
        assert sensor.read_reg(0x00) == round(state["temperature_mk"] * 1000)


def test_register_is_right_before_the_first_tick():
    sim = _sim()
    assert sim.vm.peripherals["temp_cryo"].read_reg(0x00) == 15_000  # 15 mK in microkelvin


def test_register_holds_room_temperature_and_saturates():
    sensor = _sim().vm.peripherals["temp_cryo"]
    sensor.set_value(293_150)
    assert sensor.read_reg(0x00) == 293_150_000
    sensor.set_value(5_000_000)
    assert sensor.read_reg(0x00) == 0xFFFFFFFF
    sensor.set_value(-1)
    assert sensor.read_reg(0x00) == 0


def test_enable_bit():
    sensor = _sim().vm.peripherals["temp_cryo"]
    sensor.io_handler("write", sensor.base + 0x08, 1)
    assert sensor.io_handler("read", sensor.base + 0x08, 0) == 1
