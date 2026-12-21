# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""station_approach brings the train to a stop and opens the doors (#262)."""

import random

from eosim.engine.native.simulators.railway import RailwaySimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _approach_from(speed_kmh):
    random.seed(1)
    s = RailwaySimulator(FakeVM())
    s.setup()
    s.state["speed_kmh"] = speed_kmh
    s.load_scenario("station_approach")
    return s


def test_approach_from_line_speed_stops_and_opens_doors():
    s = _approach_from(120)
    for _ in range(200):
        s.tick()
    assert s.state["speed_kmh"] == 0
    assert s.state["brake_pressure_pct"] == 0
    assert s.state["doors_open"] is True


def test_doors_stay_closed_while_moving():
    """Guard: doors never open on a moving train (also holds on master)."""
    s = _approach_from(120)
    for _ in range(200):
        s.tick()
        if s.state["speed_kmh"] > 0:
            assert s.state["doors_open"] is False


def test_heavy_brake_above_target_speed():
    """Guard: above the 30 km/h target the 40 % brake is unchanged."""
    s = _approach_from(120)
    s.tick()
    assert s.state["brake_pressure_pct"] == 40
    assert s.state["speed_kmh"] == 116.0


def test_approach_from_below_target_also_stops():
    s = _approach_from(25)
    for _ in range(100):
        s.tick()
    assert s.state["speed_kmh"] == 0
    assert s.state["doors_open"] is True
