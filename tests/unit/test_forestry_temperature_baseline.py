# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""With no fire the forestry temperature stays near its baseline (#266)."""

import random

import pytest

from eosim.engine.native.simulators.forestry import ForestrySimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _sim(seed):
    random.seed(seed)
    s = ForestrySimulator(FakeVM())
    s.setup()
    return s


@pytest.mark.parametrize("seed", range(20))
def test_idle_forest_keeps_low_fire_risk(seed):
    s = _sim(seed)
    for _ in range(5000):
        s.tick()
        assert s.state["fire_risk_level"] == "low"
    assert abs(s.state["temperature_c"] - 20.0) < 5


def test_fire_detection_still_raises_fire_risk():
    """Guard: a fire still drives the temperature past 30 C and the risk to high."""
    s = _sim(1)
    s.load_scenario("fire_detection")
    for _ in range(50):
        s.tick()
    assert s.state["temperature_c"] > 30
    assert s.state["fire_risk_level"] in ("high", "extreme")


def test_temperature_settles_back_after_the_fire():
    s = _sim(1)
    s.load_scenario("fire_detection")
    for _ in range(50):
        s.tick()
    s.load_scenario("tree_inventory")
    for _ in range(500):
        s.tick()
    assert abs(s.state["temperature_c"] - 20.0) < 5
    assert s.state["fire_risk_level"] == "low"
