# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""ptc_test enforces a red aspect: a moving train is braked to a stop (#188)."""

import random

import pytest

from eosim.engine.native.simulators.railway import RailwaySimulator


class _VM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


@pytest.fixture
def sim():
    random.seed(0)
    s = RailwaySimulator(_VM())
    s.setup()
    s.load_scenario("ptc_test")
    return s


def test_green_aspect_does_not_brake(sim):
    for _ in range(RailwaySimulator.SCENARIOS["ptc_test"]["red_at_step"]):
        sim.tick()
        state = sim.get_state()
        assert state["signal_aspect"] == "green"
        assert state["speed_kmh"] == 80
        assert state["brake_pressure_pct"] == 0
        assert state["ptc_intervention"] is False


def test_red_aspect_at_speed_ends_at_standstill_with_intervention(sim):
    for _ in range(60):
        sim.tick()
    state = sim.get_state()
    assert state["signal_aspect"] == "red"
    assert state["speed_kmh"] == 0
    assert state["brake_pressure_pct"] == 100
    assert state["ptc_intervention"] is True


def test_intervention_starts_on_the_red_tick(sim):
    red_at = RailwaySimulator.SCENARIOS["ptc_test"]["red_at_step"]
    for _ in range(red_at + 1):
        sim.tick()
    state = sim.get_state()
    assert state["ptc_intervention"] is True
    assert state["speed_kmh"] == 70  # one tick of 100 % brake from 80 km/h


def test_setup_starts_without_an_intervention():
    s = RailwaySimulator(_VM())
    s.setup()
    assert s.get_state()["ptc_intervention"] is False
