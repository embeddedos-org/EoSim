# SPDX-License-Identifier: MIT
"""Regression tests: parking (#328) and city_driving (#329) follow their target speed."""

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


def test_parking_holds_its_low_target_speed():
    sim = make()
    sim.load_scenario("parking")
    speeds = []
    for _ in range(3000):
        sim.tick()
        speeds.append(sim.state["speed_kmh"])
    target = sim.SCENARIOS["parking"]["target_speed_kmh"]
    assert max(speeds) <= target + 1
    assert abs(speeds[-1] - target) <= 1


def test_city_driving_peaks_near_its_target_speed():
    sim = make()
    sim.load_scenario("city_driving")
    speeds = []
    for _ in range(600):
        sim.tick()
        speeds.append(sim.state["speed_kmh"])
    target = sim.SCENARIOS["city_driving"]["target_speed_kmh"]
    for cycle in range(3):
        peak = max(speeds[cycle * 200 : (cycle + 1) * 200])
        assert abs(peak - target) <= 5, (cycle, peak)
    assert speeds[199] == 0  # the frequent stops are still there
