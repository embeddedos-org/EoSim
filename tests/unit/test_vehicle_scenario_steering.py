# SPDX-License-Identifier: MIT
"""Regression tests: scenarios apply the steering angle they configure."""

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


@pytest.mark.parametrize("scenario", ["highway_cruise", "city_driving", "parking"])
def test_scenario_steers_to_its_configured_angle(scenario):
    sim = make()
    sim.vm.peripherals["steering"].target_angle = -45.0
    run(sim, 50, scenario)
    assert sim.state["steering_deg"] == sim.SCENARIOS[scenario]["steering"]


def test_highway_cruise_after_parking_holds_its_heading():
    sim = make()
    run(sim, 60, "parking")
    run(sim, 50, "highway_cruise")
    gps = sim.vm.peripherals["gps0"]
    heading = gps.heading_deg
    run(sim, 100)
    assert gps.heading_deg == pytest.approx(heading)
