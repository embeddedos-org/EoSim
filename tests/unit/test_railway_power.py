# SPDX-License-Identifier: MIT
"""Regression test: railway simulator must never report negative power."""
import random

import pytest


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _make_sim():
    from eosim.engine.native.simulators.railway import RailwaySimulator

    sim = RailwaySimulator.__new__(RailwaySimulator)
    sim.vm = FakeVM()
    sim.tick_count = 0
    sim.scenario = ""
    sim._scenario_step = 0
    sim.setup()
    return sim


def test_power_kw_never_negative_at_zero_speed():
    """When the train is stationary, power_kw must stay >= 0."""
    sim = _make_sim()
    sim.state["speed_kmh"] = 0.0
    random.seed(42)
    for _ in range(200):
        sim.tick()
        assert sim.state["power_kw"] >= 0, (
            f"power_kw went negative ({sim.state['power_kw']}) at zero speed"
        )


def test_power_kw_never_negative_at_low_speed():
    """At low speed the noise term can dominate; power must still be >= 0."""
    sim = _make_sim()
    sim.state["speed_kmh"] = 0.3
    random.seed(0)
    for _ in range(200):
        sim.tick()
        assert sim.state["power_kw"] >= 0, (
            f"power_kw went negative ({sim.state['power_kw']}) at low speed"
        )
