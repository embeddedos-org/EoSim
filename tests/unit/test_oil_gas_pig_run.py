# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""pig_run never drives pipeline_integrity below 0 % (#260)."""

import random

from eosim.engine.native.simulators.oil_gas import OilGasSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _pig_run():
    random.seed(1)
    s = OilGasSimulator(FakeVM())
    s.setup()
    s.load_scenario("pig_run")
    return s


def test_long_pig_run_stops_at_zero():
    s = _pig_run()
    for _ in range(12000):
        s.tick()
        assert s.state["pipeline_integrity"] >= 0
    assert s.state["pipeline_integrity"] == 0


def test_pig_run_still_lowers_integrity_before_the_floor():
    """Guard: the decrease per tick is unchanged above zero."""
    s = _pig_run()
    for _ in range(5000):
        s.tick()
    assert abs(s.state["pipeline_integrity"] - 50.0) < 1e-6
