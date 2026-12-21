# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""A stopped DrillMotor reports no torque (#279)."""

import random

from eosim.engine.native.peripherals.actuators_industrial import DrillMotor


def _drill_then_stop(stop_ticks):
    random.seed(0)
    d = DrillMotor()
    d.rpm = 1200
    for _ in range(50):
        d.simulate_tick()
    d.rpm = 0
    for _ in range(stop_ticks):
        d.simulate_tick()
    return d


def test_torque_drops_to_zero_on_the_first_stopped_tick():
    d = _drill_then_stop(1)
    assert d.torque_nm == 0.0


def test_torque_stays_zero_while_stopped():
    d = _drill_then_stop(500)
    assert d.torque_nm == 0.0


def test_depth_holds_while_stopped():
    """Guard: depth only advances while drilling (passes before and after the fix)."""
    d = _drill_then_stop(500)
    assert abs(d.depth_m - 0.05) < 1e-9


def test_torque_follows_rpm_while_drilling():
    """Guard: drilling torque is rpm * 0.1 plus small noise (passes before and after the fix)."""
    random.seed(0)
    d = DrillMotor()
    d.rpm = 1200
    for _ in range(50):
        d.simulate_tick()
        assert abs(d.torque_nm - 120.0) < 6.0


def test_torque_resumes_when_drilling_restarts():
    """Guard: restarting the drill restores load torque (passes before and after the fix)."""
    d = _drill_then_stop(10)
    d.rpm = 600
    d.simulate_tick()
    assert abs(d.torque_nm - 60.0) < 6.0
