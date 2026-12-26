# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests: the wearable battery drains under load (#181)."""

import random

import pytest

from eosim.engine.native.simulators.wearable import WearableSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _wearable(seed=1):
    random.seed(seed)
    sim = WearableSimulator(FakeVM())
    sim.setup()
    return sim


def test_soc_in_state_matches_the_battery_from_setup():
    sim = _wearable()
    bms = sim.vm.peripherals["bms0"]
    assert sim.get_state()["soc_pct"] == round(bms.soc_percent, 1)
    sim.tick()
    assert sim.get_state()["soc_pct"] == round(bms.soc_percent, 1)


@pytest.mark.parametrize("scenario", [""] + sorted(WearableSimulator.SCENARIOS))
def test_charge_falls_monotonically_under_load(scenario):
    sim = _wearable()
    if scenario:
        sim.load_scenario(scenario)
    bms = sim.vm.peripherals["bms0"]
    soc_at_start = sim.get_state()["soc_pct"]
    previous = bms.soc_percent
    for _ in range(2000):
        sim.tick()
        assert bms.soc_percent < previous
        previous = bms.soc_percent
    assert sim.get_state()["soc_pct"] < soc_at_start


def test_a_workout_drains_faster_than_everyday_use():
    idle = _wearable()
    workout = _wearable()
    workout.load_scenario("workout_detection")
    for _ in range(2000):
        idle.tick()
        workout.tick()
    idle_soc = idle.vm.peripherals["bms0"].soc_percent
    workout_soc = workout.vm.peripherals["bms0"].soc_percent
    assert workout_soc < idle_soc


def test_leaving_a_workout_returns_to_the_everyday_load():
    """A later scenario does not keep the workout's higher drain."""
    sim = _wearable()
    sim.load_scenario("workout_detection")
    sim.load_scenario("step_counting")
    assert sim.vm.peripherals["bms0"].current_ma == WearableSimulator.LOAD_CURRENT_MA
