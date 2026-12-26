# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression test: the HVAC defrost scenario runs the compressor (#249).

_apply_scenario() sets compressor_on for 10 of every 20 defrost steps, but
tick() fell through to its "not heating, not cooling" branch and cleared it,
so compressor_on was False on every defrost tick.
"""

import random

from eosim.engine.native.simulators.hvac import HVACSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _defrost_trace(ticks):
    random.seed(1)
    sim = HVACSimulator(FakeVM())
    sim.setup()
    sim.load_scenario("defrost")
    trace = []
    for _ in range(ticks):
        sim.tick()
        trace.append(sim.state["compressor_on"])
    return sim, trace


def test_defrost_compressor_runs_ten_of_every_twenty_ticks():
    _, trace = _defrost_trace(200)
    assert trace == ([True] * 10 + [False] * 10) * 10


def test_defrost_uses_energy_while_compressor_runs():
    sim, _ = _defrost_trace(20)
    assert sim.state["energy_kwh"] > 0


def test_ventilation_still_keeps_compressor_off():
    """Guard: modes other than heat, cool and defrost keep the compressor off."""
    random.seed(1)
    sim = HVACSimulator(FakeVM())
    sim.setup()
    sim.load_scenario("ventilation")
    for _ in range(20):
        sim.tick()
        assert sim.state["compressor_on"] is False
