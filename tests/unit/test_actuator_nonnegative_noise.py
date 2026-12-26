# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""A stopped fan never reports negative rpm; an idle motor never reports negative current (#287)."""

import random

from eosim.engine.native.peripherals.actuators import MotorController
from eosim.engine.native.peripherals.actuators_environment import FanController


def test_stopped_fan_rpm_never_negative():
    random.seed(0)
    fan = FanController()
    fan.speed_pct = 0
    for _ in range(1000):
        fan.simulate_tick()
        assert fan.rpm >= 0


def test_enabled_idle_motor_current_never_negative():
    random.seed(0)
    m = MotorController()
    m.write_reg(0x10, 1)
    for _ in range(1000):
        m.simulate_tick()
        assert m.current_ma >= 0
        assert m.read_reg(0x08) < 0x80000000


def test_running_fan_rpm_follows_speed():
    """Guard: a running fan still reads about speed_pct * 30 rpm (passes before and after the fix)."""
    random.seed(1)
    fan = FanController()
    fan.speed_pct = 50
    for _ in range(200):
        fan.simulate_tick()
        assert abs(fan.rpm - 1500) < 60


def test_running_motor_current_follows_speed():
    """Guard: a running motor draws about rpm * 0.5 mA (passes before and after the fix)."""
    random.seed(2)
    m = MotorController()
    m.write_reg(0x10, 1)
    m.write_reg(0x00, 1000)
    for _ in range(300):
        m.simulate_tick()
    assert abs(m.current_ma - abs(m.speed_rpm) * 0.5) < 30
