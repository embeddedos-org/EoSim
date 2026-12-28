# SPDX-License-Identifier: MIT
"""Regression test for #337: pressure0 measures the line pressure in the state."""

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


def test_sensor_reads_the_line_pressure():
    sim = _sim()
    state = _run(sim, 1)
    sensor = sim.vm.peripherals["pressure0"]
    assert sensor.pressure_kpa == pytest.approx(state["pressure_bar"] * 100)
    assert sensor.read_reg(0x00) == pytest.approx(state["pressure_bar"] * 100_000, abs=1)


def test_leak_reaches_the_sensor():
    sim = _sim()
    _run(sim, 15, "leak_detection")
    sensor = sim.vm.peripherals["pressure0"]
    before = sensor.read_reg(0x00)
    assert _run(sim, 1)["alarm"] is True
    assert before - sensor.read_reg(0x00) > 100_000  # Pa; the leak drops 1.5 bar


def test_sensor_range_covers_the_line_pressure():
    sim = _sim()
    assert sim.vm.peripherals["pressure0"].range_kpa >= 1000  # tick() allows up to 10 bar
