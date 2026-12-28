# SPDX-License-Identifier: MIT
"""Regression tests: timed scenarios start at their first step whenever they are loaded."""

import random

import pytest

from eosim.engine.native.simulators.vehicle import VehicleSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def make(seed=1):
    random.seed(seed)
    sim = VehicleSimulator(FakeVM())
    sim.setup()
    return sim


def run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()


@pytest.mark.parametrize("ticks_before", [0, 60, 75, 145])
def test_lane_change_runs_its_sequence_from_the_start(ticks_before):
    sim = make()
    run(sim, ticks_before)
    sim.load_scenario("lane_change")
    targets = []
    for _ in range(120):
        sim.tick()
        targets.append(sim.vm.peripherals["steering"].target_angle)
    sequence = sim.SCENARIOS["lane_change"]["steering_sequence"]
    assert targets == [angle for angle in sequence for _ in range(30)]


@pytest.mark.parametrize("ticks_before", [0, 85, 150])
def test_city_driving_starts_by_driving_off(ticks_before):
    sim = make()
    run(sim, ticks_before)
    run(sim, 30, "city_driving")
    assert sim.state["speed_kmh"] > 10
    assert sim.state["brake_pct"] == 0
