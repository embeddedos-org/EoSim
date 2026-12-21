# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""The education simulator's data_collection scenario collects data (#238)."""

import random

import pytest

from eosim.engine.native.simulators.education import EducationSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


@pytest.fixture
def sim():
    random.seed(1)
    s = EducationSimulator(FakeVM())
    s.setup()
    return s


def run(sim, scenario, ticks):
    sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()


def test_data_collection_records_a_reading_every_tick(sim):
    run(sim, "data_collection", 300)
    assert sim.state["experiment_active"] is True
    assert sim.state["data_points"] == 300
    assert sim.state["timer_s"] == 300
    # The reading buffer keeps the last 100 readings, each the temp0 sensor's.
    assert len(sim.state["sensor_readings"]) == 100
    assert sim.state["sensor_readings"][-1] == round(sim.vm.peripherals["temp0"].temperature, 2)


def test_lab_experiment_still_collects(sim):
    """Guard: lab_experiment collected before the fix and still does."""
    run(sim, "lab_experiment", 300)
    assert sim.state["data_points"] == 300


def test_sensor_calibration_collects_nothing(sim):
    """Guard: a scenario that is not a data acquisition stays idle."""
    run(sim, "sensor_calibration", 300)
    assert sim.state["experiment_active"] is False
    assert sim.state["data_points"] == 0
