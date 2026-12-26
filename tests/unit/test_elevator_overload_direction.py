# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""An overloaded elevator held with its doors open reports no direction (#239)."""

import random

import pytest

from eosim.engine.native.simulators.elevator import ElevatorSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


@pytest.fixture
def sim():
    random.seed(1)
    s = ElevatorSimulator(FakeVM())
    s.setup()
    return s


def start_trip_up(sim):
    sim.state["target_floor"] = 19
    sim.tick()
    # The control: the car was travelling up before the overload.
    assert sim.state["direction"] == "up"
    assert sim.state["speed_mps"] == 2.5


def test_overload_mid_trip_reports_idle(sim):
    start_trip_up(sim)
    floor_at_overload = sim.state["current_floor"]
    sim.load_scenario("overload")
    for _ in range(50):
        sim.tick()
        assert sim.state["door_state"] == "open"
        assert sim.state["speed_mps"] == 0
        assert sim.state["direction"] == "idle"
    # The car stays where it was and keeps its destination.
    assert sim.state["current_floor"] == floor_at_overload
    assert sim.state["target_floor"] == 19


def test_overload_from_rest_reports_idle(sim):
    """Guard: a car overloaded at rest was already idle before the fix."""
    sim.load_scenario("overload")
    for _ in range(10):
        sim.tick()
    assert sim.state["direction"] == "idle"
    assert sim.state["load_kg"] == 1500
