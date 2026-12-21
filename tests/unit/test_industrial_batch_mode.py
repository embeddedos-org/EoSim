# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression test: batch_mixing reports RUNNING while the batch runs (#251).

load_scenario("batch_mixing") set mode RUNNING, but tick() recomputed the
mode from the motor alone. batch_mixing drives the valve, not the motor, so
the mode read IDLE from the first tick while the batch was being heated.
"""

import random

from eosim.engine.native.simulators.industrial import IndustrialSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _batch_sim():
    random.seed(1)
    sim = IndustrialSimulator(FakeVM())
    sim.setup()
    sim.load_scenario("batch_mixing")
    return sim


def test_mode_is_running_until_the_batch_completes():
    sim = _batch_sim()
    ticks = 0
    while not sim.state["batch_complete"]:
        sim.tick()
        ticks += 1
        assert ticks < 2000, "batch never completed"
        if not sim.state["batch_complete"]:
            assert sim.state["mode"] == "RUNNING", f"tick {ticks}"


def test_mode_is_idle_once_the_batch_is_complete():
    """Guard: a completed batch reads IDLE, as it did before the fix."""
    sim = _batch_sim()
    while not sim.state["batch_complete"]:
        sim.tick()
    sim.tick()
    assert sim.state["mode"] == "IDLE"


def test_estop_still_wins_over_a_running_batch():
    """Guard: an emergency stop during the batch reads E_STOP."""
    sim = _batch_sim()
    for _ in range(10):
        sim.tick()
    sim.load_scenario("emergency_stop")
    sim.load_scenario("batch_mixing")
    sim.tick()
    assert sim.state["mode"] == "E_STOP"
