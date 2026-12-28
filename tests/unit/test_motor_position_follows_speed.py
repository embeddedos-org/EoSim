# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""MotorController position is the integral of its speed (10 ms per tick)."""

import pytest

from eosim.engine.native.peripherals.actuators import MotorController

DEG_PER_RPM_TICK = 360 / 60 * 0.01


def _travel(motor, ticks):
    """Degrees turned over ``ticks``, without the wrap at 360."""
    total = 0.0
    for _ in range(ticks):
        before = motor.position_deg
        motor.simulate_tick()
        total += (motor.position_deg - before + 180) % 360 - 180
    return total


@pytest.mark.parametrize("direction", [1, -1])
def test_sixty_rpm_is_one_revolution_per_second(direction):
    m = MotorController()
    m.enabled = True
    m.speed_rpm = m.target_speed = 60
    m.direction = direction
    assert _travel(m, 100) == pytest.approx(360 * direction)


def test_position_advances_while_coasting():
    m = MotorController()
    m.speed_rpm = 1000
    expected = 0.0
    travelled = 0.0
    for _ in range(20):
        travelled += _travel(m, 1)
        expected += m.speed_rpm * DEG_PER_RPM_TICK
    assert expected > 500
    assert travelled == pytest.approx(expected)


@pytest.mark.parametrize("enabled", [True, False])
def test_stopped_motor_does_not_move(enabled):
    m = MotorController()
    m.enabled = enabled
    m.position_deg = 45.0
    assert _travel(m, 50) == 0
    assert m.read_reg(0x04) == 4500
