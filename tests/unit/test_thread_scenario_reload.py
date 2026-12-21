# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests: a commissioning scenario can be loaded again (#333)."""

import pytest

from eosim.engine.native.peripherals.thread import MatterCommissioning
from eosim.engine.native.simulators.thread import ThreadBorderRouterSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _sim():
    sim = ThreadBorderRouterSimulator(FakeVM())
    sim.setup()
    return sim


def test_commission_device_twice_commissions_a_second_device():
    sim = _sim()
    sim.load_scenario("commission_device")
    for _ in range(10):
        sim.tick()
    assert sim.state["commissioning_state"] == "commissioned"
    first = sim.state["last_commissioned"]

    sim.load_scenario("commission_device")
    assert sim.commissioning.state == "advertising"
    for _ in range(10):
        sim.tick()
    assert sim.state["commissioning_state"] == "commissioned"
    assert sim.state["node_count"] == 6
    assert sim.state["last_commissioned"] != first


def test_commission_timeout_while_advertising_switches_cleanly():
    sim = _sim()
    sim.load_scenario("commission_device")
    sim.tick()
    assert sim.commissioning.state == "advertising"

    sim.load_scenario("commission_timeout")
    assert sim.scenario == "commission_timeout"
    assert sim.commissioning.label == "thermostat"
    assert sim.commissioning.ticks_remaining == 60
    for _ in range(70):
        sim.tick()
    assert sim.state["commissioning_state"] == "failed"
    assert sim.state["node_count"] == 4  # the door lock never joined


def test_commission_device_after_a_timeout():
    """Guard: a failed window could already be reopened (passes on unfixed code too)."""
    sim = _sim()
    sim.load_scenario("commission_timeout")
    for _ in range(70):
        sim.tick()
    sim.load_scenario("commission_device")
    for _ in range(10):
        sim.tick()
    assert sim.state["commissioning_state"] == "commissioned"
    assert sim.state["node_count"] == 5


def test_the_peripheral_still_rejects_a_double_open():
    """Guard: the peripheral's own double-open check is unchanged (passes on unfixed code too)."""
    sim = _sim()
    sim.load_scenario("commission_device")
    assert isinstance(sim.commissioning, MatterCommissioning)
    with pytest.raises(ValueError):
        sim.commissioning.open_window(3840, 20202021)
