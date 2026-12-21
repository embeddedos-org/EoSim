# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests: voice_command clears wake_word_detected after the command (#336)."""

import random

from eosim.engine.native.simulators.speaker import SmartSpeakerSimulator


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


def _step_states(scenario, steps):
    sim = _speaker()
    sim.load_scenario(scenario)
    states = []
    for _ in range(steps):
        sim.tick()
        states.append(sim.get_state())
    return states


def test_voice_command_clears_the_wake_word_with_listening():
    states = _step_states("voice_command", 1000)
    assert states[14]["wake_word_detected"] is True
    assert states[15]["wake_word_detected"] is False
    assert states[15]["listening"] is False
    assert states[15]["command_count"] == 1
    assert all(s["wake_word_detected"] is False for s in states[15:])
    assert states[-1]["playing"] is True
    assert states[-1]["command_count"] == 1


def test_voice_command_sets_and_clears_wake_word_and_listening_together():
    states = _step_states("voice_command", 100)
    assert all(s["wake_word_detected"] == s["listening"] for s in states)


def test_wake_word_scenario_sets_and_clears_them_together():
    """Guard: the wake_word scenario already did (passes on unfixed code too)."""
    states = _step_states("wake_word", 100)
    assert all(s["wake_word_detected"] == s["listening"] for s in states)
