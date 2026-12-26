# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""The drone's altitude hold reaches its target: takeoff climbs to 10 m (#243)."""

import random

import pytest

from eosim.engine.native.simulators.drone import DroneSimulator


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


def altitudes(sim, ticks):
    out = []
    for _ in range(ticks):
        sim.tick()
        out.append(sim.state["altitude_m"])
    return out


def test_takeoff_climbs_to_10_m_and_holds(sim):
    sim.load_scenario("takeoff")
    alts = altitudes(sim, 4000)
    # Unfixed, the climb stalls at about 0.95 m for good.
    assert alts[999] == pytest.approx(10, abs=0.5)
    assert all(9 <= a <= 11 for a in alts[1000:])


def test_waypoint_mission_climbs_to_its_50_m_leg(sim):
    sim.load_scenario("waypoint_mission")
    alts = altitudes(sim, 2000)
    # Unfixed, it settles about 9 m short (40.96 m).
    assert alts[-1] == pytest.approx(50, abs=1)


def test_disarmed_drone_stays_on_the_ground(sim):
    """Guard: with no scenario the drone is disarmed and does not climb."""
    assert all(a == 0 for a in altitudes(sim, 200))
