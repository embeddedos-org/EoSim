# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""BatteryManagement's temperature noise does not accumulate."""

import random

import pytest

from eosim.engine.native.peripherals.composites import BatteryManagement

OVER_TEMP = 0b10


@pytest.mark.parametrize("seed", range(4))
def test_idle_battery_keeps_its_temperature_and_raises_no_alarm(seed):
    random.seed(seed)
    bms = BatteryManagement()
    for _ in range(20000):
        bms.simulate_tick()
        assert abs(bms.temperature_c - 25.0) < 1.0
        assert not bms.read_reg(0x14) & OVER_TEMP


def test_assigned_temperature_is_kept_even_after_a_clamped_one():
    random.seed(1)
    bms = BatteryManagement()
    for set_c, expected in ((55.0, 55.0), (100.0, 60.0), (30.0, 30.0)):
        bms.temperature_c = set_c
        for _ in range(500):
            bms.simulate_tick()
            assert -10 <= bms.temperature_c <= 60
            assert abs(bms.temperature_c - expected) < 1.0
        assert bool(bms.read_reg(0x14) & OVER_TEMP) is (expected > 50)
