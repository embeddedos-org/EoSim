# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Motor, ESC and tunnel fan reach the commanded speed, including 0 (#273).

Each stepped its speed by int(gap * gain), which is 0 once the gap is below
1 / gain, so the speed settled 9, 4 and 12 rpm short of the target for good.
"""

import random

from eosim.engine.native.peripherals.actuators import ESCController, MotorController
from eosim.engine.native.peripherals.actuators_aerodynamics import TunnelFanController

TICKS = 2000


def _motor(target):
    m = MotorController()
    m.write_reg(0x00, target)
    m.write_reg(0x10, 1)  # enable
    return m


def test_motor_reaches_target_and_stops_at_zero():
    random.seed(0)
    m = _motor(3000)
    for _ in range(TICKS):
        m.simulate_tick()
    assert m.read_reg(0x00) == 3000
    m.write_reg(0x00, 0)
    for _ in range(TICKS):
        m.simulate_tick()
    assert m.speed_rpm == 0


def test_esc_reaches_target_and_stops_at_zero():
    esc = ESCController()
    esc.write_reg(0x00, 5000)  # 50.00 % throttle -> 6000 rpm
    esc.write_reg(0x30, 1)  # armed
    esc.write_reg(0x34, 1)  # enabled
    for _ in range(TICKS):
        esc.simulate_tick()
    assert esc.read_reg(0x04) == 6000
    esc.write_reg(0x00, 0)
    for _ in range(TICKS):
        esc.simulate_tick()
    assert esc.rpm[0] == 0


def test_tunnel_fan_reaches_target_and_stops_at_zero():
    fan = TunnelFanController()
    fan.write_reg(0x00, 10000)
    for _ in range(TICKS):
        fan.simulate_tick()
    assert fan.read_reg(0x00) == 10000
    fan.write_reg(0x00, 0)
    for _ in range(TICKS):
        fan.simulate_tick()
    assert fan.fan_speed_rpm == 0


def test_motor_never_overshoots():
    """Guard: the speed approaches the target from one side (passes before the fix too)."""
    random.seed(0)
    m = _motor(3000)
    for _ in range(TICKS):
        m.simulate_tick()
        assert 0 <= m.speed_rpm <= 3000
