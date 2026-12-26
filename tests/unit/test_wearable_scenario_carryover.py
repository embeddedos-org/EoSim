# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests: a workout or sleep stage does not carry into the next scenario (#338)."""

import random

import pytest

from eosim.engine.native.simulators.wearable import WearableSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _wearable():
    random.seed(0)
    sim = WearableSimulator(FakeVM())
    sim.setup()
    return sim


def _run(sim, scenario, ticks):
    sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()


def test_sleep_tracking_after_a_workout_is_not_a_workout():
    sim = _wearable()
    _run(sim, "workout_detection", 100)
    _run(sim, "sleep_tracking", 150)
    assert sim.state["sleep_stage"] == "deep"
    assert sim.state["workout_active"] is False
    assert sim.state["workout_type"] == ""


@pytest.mark.parametrize(
    "later", ["step_counting", "heart_rate_monitor", "notification", "workout_detection"]
)
def test_a_scenario_after_sleep_tracking_has_no_sleep_stage(later):
    sim = _wearable()
    _run(sim, "sleep_tracking", 150)
    _run(sim, later, 10)
    assert sim.state["sleep_stage"] == ""


@pytest.mark.parametrize("later", ["step_counting", "heart_rate_monitor", "notification"])
def test_a_scenario_after_a_workout_has_no_workout(later):
    sim = _wearable()
    _run(sim, "workout_detection", 100)
    _run(sim, later, 10)
    assert sim.state["workout_active"] is False
    assert sim.state["workout_type"] == ""


def test_each_scenario_still_sets_its_own_values():
    """Guard: the scenarios still set their own values (passes on unfixed code too)."""
    sim = _wearable()
    _run(sim, "workout_detection", 1)
    assert sim.state["workout_active"] is True
    assert sim.state["workout_type"] == "running"
    sim = _wearable()
    _run(sim, "sleep_tracking", 1)
    assert sim.state["sleep_stage"] == "light"
