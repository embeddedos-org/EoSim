# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""PowerManager in shutdown mode reports no power, not its last run-mode value (#278)."""

import random

from eosim.engine.native.peripherals.composites_advanced import PowerManager


def test_shutdown_reports_zero_power():
    random.seed(0)
    pm = PowerManager()
    pm.simulate_tick()
    assert pm.read_reg(0x00) > 45000  # run mode, about 500 mW
    pm.power_mode = "shutdown"
    pm.simulate_tick()
    assert pm.read_reg(0x00) == 0


def test_shutdown_draws_less_than_deep_sleep():
    random.seed(0)
    pm = PowerManager()
    pm.power_mode = "deep_sleep"
    pm.simulate_tick()
    deep_sleep = pm.total_power_mw
    pm.power_mode = "shutdown"
    pm.simulate_tick()
    assert pm.total_power_mw < deep_sleep


def test_other_modes_unchanged():
    """Guard: run, sleep and deep_sleep keep their levels (passes before the fix too)."""
    random.seed(0)
    pm = PowerManager()
    for mode, lo, hi in (("run", 450, 550), ("sleep", 40, 60), ("deep_sleep", 0.3, 0.7)):
        pm.power_mode = mode
        pm.simulate_tick()
        assert lo < pm.total_power_mw < hi
