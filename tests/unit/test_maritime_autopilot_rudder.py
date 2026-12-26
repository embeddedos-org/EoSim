# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression test: autopilot_cruise centres the rudder (#256).

man_overboard puts the rudder hard over (35 degrees) and no scenario set it
back, so an autopilot_cruise loaded afterwards kept turning the ship 1.75
degrees a tick (17.5 to 192.5 degrees in 100 ticks).
"""

import random

from eosim.engine.native.simulators.maritime import MaritimeSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _sim():
    random.seed(1)
    sim = MaritimeSimulator(FakeVM())
    sim.setup()
    return sim


def test_autopilot_after_man_overboard_holds_heading():
    sim = _sim()
    sim.load_scenario("man_overboard")
    for _ in range(10):
        sim.tick()
    assert sim.state["rudder_angle"] == 35
    sim.load_scenario("autopilot_cruise")
    sim.tick()
    heading = sim.state["heading_deg"]
    for _ in range(100):
        sim.tick()
        assert sim.state["rudder_angle"] == 0
        assert sim.state["heading_deg"] == heading


def test_man_overboard_still_turns_hard():
    """Guard: man_overboard keeps its 35-degree rudder."""
    sim = _sim()
    sim.load_scenario("man_overboard")
    for _ in range(10):
        sim.tick()
    assert sim.state["rudder_angle"] == 35
    assert sim.state["heading_deg"] == 17.5
