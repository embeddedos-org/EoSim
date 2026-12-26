# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests: the satellite's battery charges in sunlight (#324)."""

import random

import pytest

from eosim.engine.native.simulators.satellite import SatelliteSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _satellite(seed):
    random.seed(seed)
    sim = SatelliteSimulator(FakeVM())
    sim.setup()
    return sim


@pytest.mark.parametrize("seed", range(3))
def test_battery_charges_in_sunlight(seed):
    sim = _satellite(seed)
    sim.load_scenario("sun_pointing")
    bms = sim.vm.peripherals["bms0"]
    sim.tick()  # the BMS ticks before the satellite sets its current
    prev = bms.soc_percent

    for _ in range(200):
        sim.tick()
        assert sim.state["in_eclipse"] is False
        assert sim.state["solar_power_w"] > 0
        assert bms.charging is True
        assert bms.soc_percent > prev
        prev = bms.soc_percent


@pytest.mark.parametrize("seed", range(3))
def test_battery_discharges_in_eclipse(seed):
    """Guard: the eclipse still runs on the battery (passes on unfixed code too)."""
    sim = _satellite(seed)
    sim.load_scenario("eclipse_power")
    bms = sim.vm.peripherals["bms0"]
    sim.tick()
    sim.tick()
    prev = bms.soc_percent

    for _ in range(200):
        sim.tick()
        assert sim.state["in_eclipse"] is True
        assert bms.charging is False
        assert bms.soc_percent < prev
        prev = bms.soc_percent
