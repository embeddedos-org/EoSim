# SPDX-License-Identifier: MIT
"""Regression tests: wind and motor failure end with the scenario that injects them."""

import random

import pytest

from eosim.engine.native.simulators.drone import DroneSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def make(seed=1):
    random.seed(seed)
    sim = DroneSimulator(FakeVM())
    sim.setup()
    return sim


def run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()


@pytest.mark.parametrize("scenario", ["takeoff", "hover", "waypoint_mission"])
def test_wind_stops_when_another_scenario_loads(scenario):
    sim = make()
    run(sim, 50, "takeoff")
    run(sim, 300, "wind_gust")
    assert sim.state["vx_mps"] > 0.2
    run(sim, 500, scenario)
    assert sim.state["vx_mps"] == pytest.approx(0, abs=0.01)
    assert sim.state["vy_mps"] == pytest.approx(0, abs=0.01)


def test_failed_motor_recovers_when_another_scenario_loads():
    sim = make()
    run(sim, 50, "takeoff")
    run(sim, 50, "motor_failure")
    assert sim.state["motor_rpm"][2] < 100
    run(sim, 50, "takeoff")
    assert sim.state["motor_failure"] == -1
    assert sim.state["motor_rpm"][2] > 1000


def test_injecting_scenarios_still_inject():
    sim = make()
    run(sim, 50, "takeoff")
    run(sim, 1, "motor_failure")
    assert sim.state["motor_failure"] == 2
    run(sim, 100, "wind_gust")
    assert sim.state["vx_mps"] > 0.1
