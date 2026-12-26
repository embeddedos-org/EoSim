# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""The agriculture temperature stays in range and is what temp0 reads (#248)."""

import random

import pytest

from eosim.engine.native.simulators.agriculture import AgricultureSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def make(seed):
    random.seed(seed)
    s = AgricultureSimulator(FakeVM())
    s.setup()
    return s


@pytest.fixture
def sim():
    return make(1)


def test_greenhouse_control_regulates_what_temp0_reads(sim):
    sensor = sim.vm.peripherals["temp0"]
    sim.load_scenario("greenhouse_control")
    for _ in range(500):
        sim.tick()
        assert sensor.temperature == sim.state["temperature_c"]
    # Unfixed, the state read 24.8 C while the sensor read 39.4 C.
    assert sensor.temperature == pytest.approx(25, abs=1.5)


def test_long_run_stays_inside_the_sensor_range():
    sim = make(7)
    sensor = sim.vm.peripherals["temp0"]
    sim.load_scenario("soil_monitoring")
    lowest = highest = sim.state["temperature_c"]
    for _ in range(200000):
        sim.tick()
        t = sim.state["temperature_c"]
        lowest = min(lowest, t)
        highest = max(highest, t)
    # Unfixed, seed 7 walks down to -47.4 C within this run.
    assert lowest >= sensor.min_c == -10
    assert highest <= sensor.max_c == 60


def test_humidity_and_ph_stay_clamped(sim):
    """Guard: the other readings were already clamped."""
    for _ in range(20000):
        sim.tick()
        assert 10 <= sim.state["humidity_pct"] <= 100
        assert 4 <= sim.state["ph_level"] <= 9
