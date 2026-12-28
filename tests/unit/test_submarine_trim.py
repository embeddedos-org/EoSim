# SPDX-License-Identifier: MIT
"""Regression tests: a scenario does not inherit the previous one's buoyancy and pitch."""

import random

import pytest

from eosim.engine.native.simulators.submarine import SubmarineSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def make(seed=1):
    random.seed(seed)
    sim = SubmarineSimulator(FakeVM())
    sim.setup()
    return sim


def run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()


@pytest.mark.parametrize("scenario", ["sonar_sweep", "waypoint_nav", "silent_running"])
def test_interrupted_dive_holds_its_depth(scenario):
    sim = make()
    run(sim, 100, "dive_sequence")
    depth = sim.state["depth_m"]
    assert 10 < depth < 50
    run(sim, 3000, scenario)
    assert sim.state["depth_m"] == pytest.approx(depth)
    assert sim.state["pitch_deg"] == 0


def test_level_trim_after_surfacing():
    sim = make()
    run(sim, 100, "dive_sequence")
    run(sim, 100, "emergency_surface")
    assert sim.state["depth_m"] == 0
    run(sim, 1, "silent_running")
    assert sim.state["pitch_deg"] == 0


def test_dive_and_surface_still_drive_the_depth():
    sim = make()
    run(sim, 600, "dive_sequence")
    assert sim.state["depth_m"] == pytest.approx(100, abs=0.5)
    run(sim, 50, "emergency_surface")
    assert sim.state["depth_m"] < 80
