# SPDX-License-Identifier: MIT
"""Regression tests: emergency_braking brakes from speed, with ABS (#331)."""

import random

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


def test_emergency_braking_stops_a_moving_vehicle_with_abs():
    sim = make()
    sim.load_scenario("emergency_braking")
    brake = sim.vm.peripherals["brake"]
    speeds, abs_seen = [], False
    for _ in range(60):
        sim.tick()
        speeds.append(sim.state["speed_kmh"])
        abs_seen = abs_seen or brake.abs_active
    assert speeds[0] > 90
    assert speeds == sorted(speeds, reverse=True)
    assert abs_seen
    assert speeds[-1] == 0
    assert brake.abs_active is False


def test_a_faster_vehicle_keeps_its_own_speed():
    sim = make()
    sim.state["speed_kmh"] = 130
    sim.load_scenario("emergency_braking")
    assert sim.state["speed_kmh"] == 130
