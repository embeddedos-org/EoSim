# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests: the alarm_trigger scenario dismisses its alarm (#334)."""

import random

from eosim.engine.native.simulators.speaker import SmartSpeakerSimulator

DISMISS_STEP = 40  # SmartSpeakerSimulator.ALARM_DISMISS_STEP


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _speaker():
    random.seed(0)
    sim = SmartSpeakerSimulator(FakeVM())
    sim.setup()
    return sim


def _ticks(sim, n):
    for _ in range(n):
        sim.tick()


def test_alarm_rings_then_is_dismissed():
    sim = _speaker()
    sim.load_scenario("alarm_trigger")
    _ticks(sim, 11)  # step 10
    assert sim.state["playing"] is True
    assert sim.state["volume_pct"] == 100

    _ticks(sim, DISMISS_STEP - 10)
    assert sim.state["playing"] is False
    assert sim.state["volume_pct"] == 50

    _ticks(sim, 1000)
    assert sim.state["playing"] is False
    assert sim.state["volume_pct"] == 50
    assert SmartSpeakerSimulator.ALARM_DISMISS_STEP == DISMISS_STEP


def test_dismiss_restores_the_volume_set_before_the_alarm():
    sim = _speaker()
    sim.state["volume_pct"] = 30
    sim.load_scenario("alarm_trigger")
    _ticks(sim, DISMISS_STEP + 1)
    assert sim.state["volume_pct"] == 30


def test_a_later_scenario_does_not_inherit_the_alarm():
    sim = _speaker()
    sim.load_scenario("alarm_trigger")
    _ticks(sim, 100)
    sim.load_scenario("wake_word")
    _ticks(sim, 30)
    assert sim.state["playing"] is False
    assert sim.state["volume_pct"] == 50


def test_alarm_rings_until_the_dismiss_step():
    """Guard: the alarm still rings from step 10 (passes on unfixed code too)."""
    sim = _speaker()
    sim.load_scenario("alarm_trigger")
    _ticks(sim, 10)
    assert sim.state["playing"] is False
    for _ in range(DISMISS_STEP - 10):
        sim.tick()
        assert sim.state["playing"] is True
        assert sim.state["volume_pct"] == 100
