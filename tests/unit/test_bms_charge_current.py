# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""BatteryManagement charges at a rate set by the current (#213)."""

import pytest

from eosim.engine.native.peripherals.composites import BatteryManagement


def _run(charging, current_reg, ticks=1000):
    bms = BatteryManagement("bms0", 0x40500000, 16, 100000)  # as energy.py builds it
    bms.write_reg(0x10, int(charging))
    bms.write_reg(0x04, current_reg)
    start = bms.soc_percent
    for _ in range(ticks):
        bms.simulate_tick()
    return bms.soc_percent - start


def test_charging_with_no_current_does_not_change_soc():
    assert _run(True, 0) == 0


def test_twice_the_charge_current_charges_twice_as_fast():
    one = _run(True, 5_000_000)  # 50 A
    two = _run(True, 10_000_000)  # 100 A
    assert one > 0
    assert two == pytest.approx(2 * one)


def test_charge_and_discharge_at_equal_current_are_equal_and_opposite():
    up = _run(True, 10_000_000)
    down = _run(False, 10_000_000)
    assert up == pytest.approx(1.0)  # 100 A into 100 Ah for 1000 ticks
    assert down == pytest.approx(-up)


def test_charging_stops_at_full():
    bms = BatteryManagement("bms0", 0x40500000, 16, 100000)
    bms.soc_percent = 99.99999
    bms.write_reg(0x10, 1)
    bms.write_reg(0x04, 10_000_000)
    for _ in range(10):
        bms.simulate_tick()
    assert bms.soc_percent == 100
