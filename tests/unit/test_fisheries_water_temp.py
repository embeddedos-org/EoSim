# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""The fisheries water temperature stays in range and is what temp_water reads (#241)."""

import random

import pytest

from eosim.engine.native.simulators.fisheries import FisheriesSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


@pytest.fixture
def sim():
    random.seed(1)
    s = FisheriesSimulator(FakeVM())
    s.setup()
    return s


def test_long_run_stays_inside_the_sensor_range():
    random.seed(7)
    sim = FisheriesSimulator(FakeVM())
    sim.setup()
    sensor = sim.vm.peripherals["temp_water"]
    sim.load_scenario("water_quality")
    lowest = highest = sim.state["water_temp_c"]
    for _ in range(200000):
        sim.tick()
        t = sim.state["water_temp_c"]
        lowest = min(lowest, t)
        highest = max(highest, t)
    # Seed 7 walks below freezing within this run on the unfixed code (-16.7 C in the issue).
    assert lowest >= sensor.min_c == 0
    assert highest <= sensor.max_c == 35


def test_state_and_sensor_register_agree_every_tick(sim):
    sensor = sim.vm.peripherals["temp_water"]
    sim.load_scenario("water_quality")
    for _ in range(500):
        sim.tick()
        assert sensor.temperature == sim.state["water_temp_c"]
        assert sensor.read_reg(0x00) == int(sim.state["water_temp_c"] * 100) & 0xFFFFFFFF


def test_dissolved_oxygen_and_ph_stay_clamped(sim):
    """Guard: the other water-quality readings were already clamped."""
    for _ in range(20000):
        sim.tick()
        assert 2 <= sim.state["dissolved_oxygen_ppm"] <= 14
        assert 5 <= sim.state["ph_level"] <= 9
