# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""The aircraft autopilot disengages when a non-autopilot scenario replaces cruise (#233)."""

import random

import pytest

from eosim.engine.native.simulators.aircraft import AircraftSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


@pytest.fixture
def sim():
    random.seed(1)
    s = AircraftSimulator(FakeVM())
    s.setup()
    return s


def run(sim, scenario, ticks):
    sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()


@pytest.mark.parametrize(
    "scenario", ["takeoff", "approach", "landing", "engine_failure", "stall_recovery"]
)
def test_a_non_autopilot_scenario_disengages_the_autopilot(sim, scenario):
    run(sim, "cruise", 50)
    assert sim.state["autopilot"] is True
    run(sim, scenario, 50)
    assert sim.state["autopilot"] is False
    assert sim.get_state()["autopilot"] is False


@pytest.mark.parametrize("scenario", ["cruise", "autopilot_engage"])
def test_the_autopilot_scenarios_engage_it(sim, scenario):
    """Guard: cruise and autopilot_engage still engage the autopilot."""
    run(sim, "takeoff", 50)
    run(sim, scenario, 50)
    assert sim.state["autopilot"] is True


def test_autopilot_engage_after_engine_failure_engages_it_again(sim):
    run(sim, "cruise", 50)
    run(sim, "engine_failure", 50)
    assert sim.state["autopilot"] is False
    run(sim, "autopilot_engage", 10)
    assert sim.state["autopilot"] is True
