# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""radar_scan's threat level follows the target count on every tick (#223)."""

import random

import pytest

from eosim.engine.native.simulators.defense import DefenseSimulator


class _VM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _expected(count):
    if count > 4:
        return "red"
    if count > 2:
        return "yellow"
    return "green"


@pytest.mark.parametrize("seed", range(20))
def test_threat_level_matches_target_count_every_tick(seed):
    random.seed(seed)
    sim = DefenseSimulator(_VM())
    sim.setup()
    sim.load_scenario("radar_scan")
    seen = set()
    for _ in range(500):
        sim.tick()
        state = sim.get_state()
        assert state["threat_level"] == _expected(state["target_count"])
        seen.add(state["threat_level"])
    assert seen == {"green", "yellow", "red"}


def test_jamming_response_still_raises_red():
    random.seed(0)
    sim = DefenseSimulator(_VM())
    sim.setup()
    sim.load_scenario("jamming_response")
    for _ in range(12):
        sim.tick()
    assert sim.get_state()["threat_level"] == "red"
