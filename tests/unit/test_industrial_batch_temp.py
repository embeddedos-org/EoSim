# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression test: batch_mixing stops heating at its 65 degC target (#250).

The heating rule added 0.1 degC a tick whenever ``target - temperature`` was
below 0.5, which a batch above its target also satisfies, so the batch was
heated without end until the temp0 range limit of 200 degC.
"""

import random

import pytest

from eosim.engine.native.simulators.industrial import IndustrialSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


TARGET_C = IndustrialSimulator.SCENARIOS["batch_mixing"]["temp_target"]
# temp0's own drift moves the reading by a few degrees around the target
# (20 seeds x 3000 ticks with the fix: 57.9 to 74.6 degC after tick 1000).
TOLERANCE_C = 15


def _batch_temps(seed, ticks=3000):
    random.seed(seed)
    sim = IndustrialSimulator(FakeVM())
    sim.setup()
    sim.load_scenario("batch_mixing")
    temps = []
    for _ in range(ticks):
        sim.tick()
        temps.append(sim.state["process_temp"])
    return sim, temps


@pytest.mark.parametrize("seed", range(20))
def test_batch_holds_near_target(seed):
    _, temps = _batch_temps(seed)
    settled = temps[1000:]
    assert max(settled) < TARGET_C + TOLERANCE_C
    assert min(settled) > TARGET_C - TOLERANCE_C


def test_batch_still_completes():
    """Guard: the batch reaches its target and reports completion."""
    sim, temps = _batch_temps(1, ticks=500)
    assert sim.state["batch_complete"] is True
    assert max(temps) >= TARGET_C - 1
