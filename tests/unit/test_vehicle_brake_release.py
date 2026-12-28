# SPDX-License-Identifier: MIT
"""Regression tests: a scenario does not inherit the previous one's brake (#330)."""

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


@pytest.mark.parametrize("scenario", ["highway_cruise", "parking"])
def test_vehicle_drives_off_after_emergency_braking(scenario):
    sim = make()
    run(sim, 20, "emergency_braking")
    run(sim, 100, scenario)
    assert sim.state["brake_pct"] == 0
    assert sim.state["speed_kmh"] > 1


def test_abs_flag_does_not_outlive_an_interrupted_emergency_stop():
    sim = make()
    sim.state["speed_kmh"] = 100
    run(sim, 2, "emergency_braking")
    brake = sim.vm.peripherals["brake"]
    assert brake.abs_active is True
    run(sim, 1, "lane_change")
    assert brake.abs_active is False
    assert brake.target_pct == 0


def test_reloading_emergency_braking_keeps_the_brake_on():
    sim = make()
    run(sim, 20, "emergency_braking")
    run(sim, 1, "emergency_braking")
    assert sim.vm.peripherals["brake"].target_pct == 100
    assert sim.state["brake_pct"] > 99
