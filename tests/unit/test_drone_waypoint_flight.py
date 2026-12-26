# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""The drone's waypoint_mission flies to each of its waypoints (#244)."""

import math
import random

import pytest

from eosim.engine.native.simulators.drone import DroneSimulator

WAYPOINTS = DroneSimulator.SCENARIOS["waypoint_mission"]["waypoints"]


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


@pytest.fixture
def sim():
    random.seed(1)
    s = DroneSimulator(FakeVM())
    s.setup()
    return s


def distance_m(gps, wp):
    # The simulator's own flat-earth distance.
    return math.hypot(wp[0] - gps.latitude, wp[1] - gps.longitude) * 111320


def test_mission_reaches_every_waypoint(sim):
    gps = sim.vm.peripherals["gps0"]
    sim.load_scenario("waypoint_mission")
    reached_at = {}
    for tick in range(5000):
        before = sim._waypoint_idx
        sim.tick()
        if sim._waypoint_idx != before:
            # A waypoint is consumed when the fix is within 5 m of it.
            assert distance_m(gps, WAYPOINTS[before]) < 5
            reached_at[before] = tick
    # Unfixed, the second waypoint stays about 140 m away for good.
    assert sorted(reached_at) == [0, 1, 2]
    assert gps.speed_mps == 0.0


def test_ground_speed_follows_the_pitch_command_toward_the_waypoint(sim):
    gps = sim.vm.peripherals["gps0"]
    sim.load_scenario("waypoint_mission")
    for _ in range(10):
        sim.tick()
    start = distance_m(gps, WAYPOINTS[1])
    assert gps.speed_mps == 20.0
    for _ in range(100):
        sim.tick()
    # 100 ticks at 20 m/s and 0.01 s per tick is 20 m along the heading; the
    # flat-earth distance (no cos(latitude) on longitude) reads it as about 21 m.
    assert start - distance_m(gps, WAYPOINTS[1]) == pytest.approx(20, rel=0.1)


def test_leaving_waypoint_mode_stops_the_drone(sim):
    gps = sim.vm.peripherals["gps0"]
    sim.load_scenario("waypoint_mission")
    for _ in range(50):
        sim.tick()
    assert gps.speed_mps > 0
    sim.load_scenario("hover")
    sim.tick()
    assert gps.speed_mps == 0.0


def test_takeoff_does_not_move_the_drone(sim):
    """Guard: outside waypoint flight the ground speed stays 0."""
    gps = sim.vm.peripherals["gps0"]
    sim.load_scenario("takeoff")
    for _ in range(500):
        sim.tick()
        assert gps.speed_mps == 0.0
