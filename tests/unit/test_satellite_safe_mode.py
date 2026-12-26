# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests: the safe_mode scenario stays in SAFE (#323)."""

import random

import pytest

from eosim.engine.native.simulators.satellite import SatelliteSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _satellite(seed, ticks_before=0):
    random.seed(seed)
    sim = SatelliteSimulator(FakeVM())
    sim.setup()
    for _ in range(ticks_before):
        sim.tick()
    return sim


@pytest.mark.parametrize("ticks_before", [0, 1000, 4000])
@pytest.mark.parametrize("seed", range(3))
def test_safe_mode_holds_safe_with_a_healthy_battery(seed, ticks_before):
    sim = _satellite(seed, ticks_before)
    sim.load_scenario("safe_mode")
    assert sim.vm.peripherals["bms0"].soc_percent > 50

    for _ in range(500):
        sim.tick()
        assert sim.state["mode"] == "SAFE"
        assert sim.vm.peripherals["reaction_wheel"].enabled is False


def test_safe_mode_ends_when_the_battery_recovers_from_low():
    """Guard: a recovery from a low battery still ends SAFE (passes on unfixed code too)."""
    sim = _satellite(0)
    sim.load_scenario("safe_mode")
    bms = sim.vm.peripherals["bms0"]

    bms.soc_percent = 40.0
    for _ in range(5):
        sim.tick()
        assert sim.state["mode"] == "SAFE"

    bms.soc_percent = 60.0
    sim.tick()
    assert sim.state["mode"] == "NOMINAL"


def test_reentering_safe_mode_needs_a_new_low_battery():
    sim = _satellite(0)
    bms = sim.vm.peripherals["bms0"]
    sim.load_scenario("safe_mode")
    bms.soc_percent = 40.0
    sim.tick()
    bms.soc_percent = 60.0
    sim.tick()
    assert sim.state["mode"] == "NOMINAL"

    sim.load_scenario("safe_mode")
    for _ in range(10):
        sim.tick()
        assert sim.state["mode"] == "SAFE"


def test_a_later_scenario_leaves_safe():
    """Guard: loading another scenario still ends SAFE (passes on unfixed code too)."""
    sim = _satellite(0)
    sim.load_scenario("safe_mode")
    sim.load_scenario("sun_pointing")
    sim.tick()
    assert sim.state["mode"] == "SUN_POINTING"
