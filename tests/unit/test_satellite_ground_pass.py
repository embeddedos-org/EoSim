# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests: the ground_pass scenario downlinks through a pass (#325)."""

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


# Contact windows are orbit positions 0-599 of every 1800; these load the
# scenario just before, inside, at the end of and well outside a window.
@pytest.mark.parametrize("ticks_before", [599, 600, 700, 1200, 1798, 3000, 5000])
@pytest.mark.parametrize("seed", range(2))
def test_ground_pass_loaded_outside_a_window_downlinks_a_full_pass(seed, ticks_before):
    sim = _satellite(seed, ticks_before)
    sim.load_scenario("ground_pass")

    for i in range(600):
        sim.tick()
        assert sim.state["ground_contact"] is True
        assert sim.state["mode"] == "COMMS"
        assert sim.state["data_downlinked_kb"] == 10 * (i + 1)

    sim.tick()
    assert sim.state["ground_contact"] is False
    assert sim.state["mode"] == "NOMINAL"


def test_ground_pass_after_eclipse_power_moved_the_orbit():
    sim = _satellite(0, 10)
    sim.load_scenario("eclipse_power")
    for _ in range(700):
        sim.tick()
    sim.load_scenario("ground_pass")
    for _ in range(50):
        sim.tick()
        assert sim.state["mode"] == "COMMS"


@pytest.mark.parametrize("ticks_before", [0, 300, 1800])
def test_ground_pass_loaded_inside_a_window_keeps_the_orbit(ticks_before):
    """Guard: inside a window the pass carries on and the orbit is not moved
    (passes on unfixed code too)."""
    sim = _satellite(0, ticks_before)
    sim.load_scenario("ground_pass")
    ticks = 0
    while sim.state["mode"] == "COMMS":
        sim.tick()
        ticks += 1
    assert ticks == 600 - ticks_before % 1800
    assert sim.tick_count % 1800 == 600
