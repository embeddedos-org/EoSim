# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Android deep sleep drains the battery more slowly than doze (#235)."""

import random

import pytest

from eosim.engine.native.simulators.android import AndroidSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


@pytest.fixture
def sim():
    random.seed(1)
    s = AndroidSimulator(FakeVM())
    s.setup()
    return s


def drain_by_mode(sim):
    """Battery drop and current on one tick in each power_management phase."""
    sim.load_scenario("power_management")
    seen = {}
    for step in range(80):
        before = sim.state["battery_pct"]
        sim.tick()
        if step in (20, 45, 70):
            seen[sim.state["power_mode"]] = (
                before - sim.state["battery_pct"],
                sim.state["current_ma"],
            )
    return seen


def test_deep_sleep_drains_less_than_doze(sim):
    seen = drain_by_mode(sim)
    assert set(seen) == {"normal", "doze", "deep_sleep"}
    assert seen["deep_sleep"][0] < seen["doze"][0] < seen["normal"][0]
    assert seen["deep_sleep"][1] < seen["doze"][1] < seen["normal"][1]


def test_deep_sleep_current_is_half_a_milliamp(sim):
    seen = drain_by_mode(sim)
    assert seen["deep_sleep"][0] == pytest.approx(0.0005)
    assert seen["deep_sleep"][1] == pytest.approx(0.5)


def test_doze_and_normal_drain_are_unchanged(sim):
    """Guard: doze 0.001 %/tick (1 mA) and screen-off normal 0.005 %/tick (5 mA)."""
    seen = drain_by_mode(sim)
    assert seen["doze"] == pytest.approx((0.001, 1.0))
    assert seen["normal"] == pytest.approx((0.005, 5.0))
