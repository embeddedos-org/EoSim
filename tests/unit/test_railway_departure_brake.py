# SPDX-License-Identifier: MIT
"""Regression tests: departure_sequence releases a brake left on by an earlier scenario."""

import random

import pytest

from eosim.engine.native.simulators.railway import RailwaySimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def make(seed=1):
    random.seed(seed)
    sim = RailwaySimulator(FakeVM())
    sim.setup()
    return sim


def run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()


@pytest.mark.parametrize("before", ["emergency_brake", "station_approach"])
def test_train_departs_after_a_braking_scenario(before):
    sim = make()
    run(sim, 100, "departure_sequence")
    run(sim, 3, before)
    assert sim.state["brake_pressure_pct"] > 0
    run(sim, 100, "departure_sequence")
    assert sim.state["brake_pressure_pct"] == 0
    assert sim.state["speed_kmh"] == 120


def test_brake_stays_on_until_the_signal_clears():
    sim = make()
    run(sim, 50, "emergency_brake")
    run(sim, 15, "departure_sequence")
    assert sim.state["signal_aspect"] == "red"
    assert sim.state["brake_pressure_pct"] == 100
    assert sim.state["speed_kmh"] == 0
    run(sim, 1)
    assert sim.state["signal_aspect"] == "green"
    assert sim.state["brake_pressure_pct"] == 0
