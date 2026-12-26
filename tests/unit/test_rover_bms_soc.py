# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""The rover's BMS reports the same charge as battery_pct (#264)."""

import random

import pytest

from eosim.engine.native.simulators.rover import RoverSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _rover():
    random.seed(1)
    s = RoverSimulator(FakeVM())
    s.setup()
    return s


def test_bms_soc_matches_battery_after_a_tick():
    s = _rover()
    s.tick()
    bms = s.vm.peripherals["bms0"]
    assert bms.soc_percent == s.state["battery_pct"]
    assert bms.read_reg(0x08) == int(s.state["battery_pct"] * 100)


@pytest.mark.parametrize("scenario", ["traverse", "dust_storm"])
def test_bms_soc_follows_battery_through_a_scenario(scenario):
    s = _rover()
    s.state["battery_pct"] = 50.0
    s.load_scenario(scenario)
    bms = s.vm.peripherals["bms0"]
    for _ in range(500):
        s.tick()
        assert bms.soc_percent == s.state["battery_pct"]
    assert bms.soc_percent != 85.0
