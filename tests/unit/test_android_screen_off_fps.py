# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""The Android simulator reports 0 fps while the screen is off (#234)."""

import random

import pytest

from eosim.engine.native.simulators.android import AndroidSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


@pytest.fixture
def sim():
    random.seed(1)
    s = AndroidSimulator(FakeVM())
    s.setup()
    return s


def screen_on(sim):
    sim.load_scenario("boot_sequence")
    for _ in range(60):
        sim.tick()
    assert sim.state["screen_on"] is True
    assert sim.state["fps"] >= 115


def test_power_management_reports_zero_fps_while_the_screen_is_off(sim):
    screen_on(sim)
    sim.load_scenario("power_management")
    for step in range(80):
        sim.tick()
        if step >= 10:
            # Screen off from step 10, through doze (30) and deep sleep (60).
            assert sim.state["screen_on"] is False
            assert sim.state["fps"] == 0, step


def test_the_screen_coming_back_restores_the_frame_rate(sim):
    """Guard: with the screen on again, fps is the refresh rate less up to 5."""
    screen_on(sim)
    sim.load_scenario("power_management")
    for _ in range(85):
        sim.tick()
    assert sim.state["screen_on"] is True
    assert 115 <= sim.state["fps"] <= 120
