# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""emergency_brake starts from full speed and brakes to a stop (#189)."""

import random

import pytest

from eosim.engine.native.simulators.railway import RailwaySimulator


class _VM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


@pytest.fixture
def sim():
    random.seed(0)
    s = RailwaySimulator(_VM())
    s.setup()
    return s


def test_scenario_starts_at_full_speed(sim):
    sim.load_scenario("emergency_brake")
    assert sim.get_state()["speed_kmh"] == 120


def test_speed_falls_every_tick_to_standstill_while_distance_grows(sim):
    sim.load_scenario("emergency_brake")
    speeds = [sim.get_state()["speed_kmh"]]
    distances = [sim.get_state()["distance_km"]]
    while speeds[-1] > 0:
        sim.tick()
        speeds.append(sim.get_state()["speed_kmh"])
        distances.append(sim.get_state()["distance_km"])
        assert len(speeds) < 50, "the train never stopped"
    # 100 % brake takes 10 km/h a tick: 120 km/h to 0 in 12 ticks.
    assert len(speeds) == 13
    assert all(b < a for a, b in zip(speeds, speeds[1:]))
    assert all(b > a for a, b in zip(distances, distances[1:-1]))
    for _ in range(10):
        sim.tick()
    assert sim.get_state()["speed_kmh"] == 0
    assert sim.get_state()["brake_pressure_pct"] == 100


def test_other_scenarios_keep_the_speed_they_were_at(sim):
    sim.load_scenario("station_approach")
    assert sim.get_state()["speed_kmh"] == 0
