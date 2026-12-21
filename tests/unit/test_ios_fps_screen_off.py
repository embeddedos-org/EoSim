# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression test: the iOS frame rate is 0 while the screen is off (#252).

tick() wrote fps only while the screen was on, so after power_management
turned the screen off fps kept its last ProMotion value (about 120 Hz).
"""

import random

from eosim.engine.native.simulators.ios import IOSSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _sim():
    random.seed(1)
    sim = IOSSimulator(FakeVM())
    sim.setup()
    return sim


def test_fps_is_zero_while_power_management_has_the_screen_off():
    sim = _sim()
    sim.load_scenario("face_id_unlock")
    for _ in range(3):
        sim.tick()
    assert sim.state["screen_on"] is True
    assert sim.state["fps"] > 0
    sim.load_scenario("power_management")
    off_ticks = 0
    for _ in range(50):
        sim.tick()
        if not sim.state["screen_on"]:
            off_ticks += 1
            assert sim.state["fps"] == 0
    assert off_ticks > 0


def test_fps_returns_when_the_screen_comes_back_on():
    """Guard: power_management turns the screen on again at step 50."""
    sim = _sim()
    sim.load_scenario("power_management")
    for _ in range(60):
        sim.tick()
    assert sim.state["screen_on"] is True
    assert sim.state["fps"] >= sim.state["promotion_hz"] - 3
