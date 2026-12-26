# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests: emergency_vehicle's range and platooning's rate do not persist (#339)."""

import random

import pytest

from eosim.engine.native.simulators.v2x import AutomotiveV2XSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _v2x():
    random.seed(0)
    sim = AutomotiveV2XSimulator(FakeVM())
    sim.setup()
    return sim


def _run(sim, scenario, ticks):
    sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()


@pytest.mark.parametrize("earlier", ["emergency_vehicle", "platooning"])
@pytest.mark.parametrize("later", ["bsm_broadcast", "intersection_alert", "road_hazard"])
def test_later_scenarios_run_at_the_default_rate_and_range(earlier, later):
    """The platooning -> bsm_broadcast case is a guard (passes on unfixed code too):
    bsm_broadcast already set the rate back to 10 Hz and platooning leaves the range."""
    sim = _v2x()
    _run(sim, earlier, 100)
    _run(sim, later, 100)
    assert sim.state["message_rate_hz"] == 10
    assert sim.state["range_m"] == 300

    sent = sim.state["bsm_sent"]
    sim.tick()
    assert sim.state["bsm_sent"] - sent == 10


def test_emergency_vehicle_then_platooning_has_the_default_range():
    sim = _v2x()
    _run(sim, "emergency_vehicle", 10)
    _run(sim, "platooning", 10)
    assert sim.state["message_rate_hz"] == 50
    assert sim.state["range_m"] == 300


def test_each_scenario_still_sets_its_own_values():
    """Guard: emergency_vehicle and platooning still set their values (passes on unfixed code too)."""
    sim = _v2x()
    _run(sim, "emergency_vehicle", 1)
    assert sim.state["message_rate_hz"] == 20
    assert sim.state["range_m"] == 500
    sim = _v2x()
    _run(sim, "platooning", 1)
    assert sim.state["message_rate_hz"] == 50
