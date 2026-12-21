# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""ai_patrol spawns its guards and they patrol (#265)."""

import math
import random

from eosim.engine.native.simulators.gaming import GamingSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _patrol():
    random.seed(1)
    s = GamingSimulator(FakeVM())
    s.setup()
    s.load_scenario("ai_patrol")
    return s


def test_ai_patrol_spawns_guard_count_guards():
    s = _patrol()
    guards = GamingSimulator.SCENARIOS["ai_patrol"]["guard_count"]
    for _ in range(300):
        s.tick()
    assert s.state["entity_count"] == guards
    assert s.state["active_entities"] == guards


def test_guards_head_for_the_current_waypoint():
    s = _patrol()
    for _ in range(250):
        s.tick()
    # Step 249 is in the third 100-step leg: waypoint 2 of 6.
    angle = 2 * math.pi * 2 / 6
    guards = s.vm.peripherals["entities"].entities
    assert guards
    for ent in guards:
        assert ent["velocity"][0] == math.cos(angle) * 2
        assert ent["velocity"][1] == math.sin(angle) * 2
