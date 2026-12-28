# SPDX-License-Identifier: MIT
"""Regression tests: a released vehicle slows down (#327) and highway_cruise holds 110 km/h (#326)."""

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


def test_vehicle_coasts_down_with_throttle_and_brake_released():
    sim = make()
    throttle = sim.vm.peripherals["throttle"]
    throttle.write_reg(0x00, 4000)
    run(sim, 60)
    throttle.write_reg(0x00, 0)
    run(sim, 100)
    released = sim.state["speed_kmh"]
    run(sim, 1000)
    after_1000 = sim.state["speed_kmh"]
    run(sim, 9000)
    assert released > 100
    assert after_1000 < released * 0.9
    assert sim.state["speed_kmh"] < released * 0.2


def test_highway_cruise_settles_at_its_target_speed():
    sim = make()
    run(sim, 1500, "highway_cruise")
    target = sim.SCENARIOS["highway_cruise"]["target_speed_kmh"]
    for _ in range(500):
        sim.tick()
        assert sim.state["speed_kmh"] == pytest.approx(target, abs=1)


def test_speed_written_to_the_state_takes_effect():
    sim = make()
    run(sim, 10)
    sim.state["speed_kmh"] = 80
    sim.tick()
    assert 79 < sim.state["speed_kmh"] <= 80
