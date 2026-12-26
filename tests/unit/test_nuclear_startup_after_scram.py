# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression test: startup_sequence honours the scram latch (#258).

steady_state keeps the rods fully inserted while scram_active is set, but
startup_sequence withdrew them 0.5 % a tick regardless, so after a scram the
reactor climbed back to about 100 % power with scram_active still True.
"""

import random

import pytest

from eosim.engine.native.simulators.nuclear import NuclearSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _sim():
    random.seed(1)
    sim = NuclearSimulator(FakeVM())
    sim.setup()
    return sim


@pytest.mark.parametrize("trip", ["scram", "coolant_loss"])
def test_startup_after_a_trip_keeps_the_rods_in(trip):
    sim = _sim()
    sim.load_scenario(trip)
    for _ in range(40):
        sim.tick()
    assert sim.state["scram_active"] is True
    sim.load_scenario("startup_sequence")
    for _ in range(200):
        sim.tick()
        assert sim.state["control_rod_pct"] == 100
        assert sim.state["reactor_power_pct"] < 5


def test_startup_without_a_scram_still_withdraws_the_rods():
    """Guard: a normal startup withdraws 0.5 % a tick and reaches power."""
    sim = _sim()
    sim.load_scenario("startup_sequence")
    for _ in range(10):
        sim.tick()
    assert sim.state["control_rod_pct"] == 95
    for _ in range(190):
        sim.tick()
    assert sim.state["control_rod_pct"] == 0
    assert sim.state["reactor_power_pct"] > 95
