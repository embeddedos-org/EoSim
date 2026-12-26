# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression test: maritime engine_rpm follows the ship speed (#255).

engine_rpm was written only by autopilot_cruise, so after man_overboard
stopped the ship (0 knots) or port_approach slowed it to 2 knots the state
still read the cruise value of 1499 rpm.
"""

import random

import pytest

from eosim.engine.native.simulators.maritime import MaritimeSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _cruising_sim():
    random.seed(1)
    sim = MaritimeSimulator(FakeVM())
    sim.setup()
    sim.load_scenario("autopilot_cruise")
    for _ in range(100):
        sim.tick()
    return sim


@pytest.mark.parametrize(
    "scenario,ticks,knots",
    [("man_overboard", 20, 0), ("port_approach", 200, 2), ("storm_response", 100, 3)],
)
def test_engine_rpm_follows_speed_after_cruise(scenario, ticks, knots):
    sim = _cruising_sim()
    sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()
        assert sim.state["engine_rpm"] == int(sim.state["speed_knots"] * 100)
    assert sim.state["speed_knots"] == knots
    assert sim.state["engine_rpm"] == knots * 100


def test_cruise_rpm_unchanged():
    """Guard: autopilot_cruise still reads 100 rpm per knot."""
    sim = _cruising_sim()
    assert sim.state["engine_rpm"] == int(sim.state["speed_knots"] * 100)
    assert sim.state["engine_rpm"] > 1400
