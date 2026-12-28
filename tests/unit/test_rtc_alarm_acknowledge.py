# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""An RTCModule alarm triggers once and can be acknowledged."""

import pytest

from eosim.engine.native.peripherals.composites import RTCModule

TIME, ALARM, CTRL = 0x00, 0x04, 0x08
RUN_AND_ALARM = 0b101
ACK = 0b111
TRIGGERED = 0b010


def _tick(rtc, n):
    for _ in range(n):
        rtc.simulate_tick()
    return bool(rtc.read_reg(CTRL) & TRIGGERED)


@pytest.fixture
def rtc():
    """A clock whose alarm at 1003 has fired and been acknowledged."""
    rtc = RTCModule()
    rtc.write_reg(TIME, 1000)
    rtc.write_reg(ALARM, 1003)
    rtc.write_reg(CTRL, RUN_AND_ALARM)
    assert _tick(rtc, 2) is False
    assert _tick(rtc, 1) is True
    rtc.write_reg(CTRL, ACK)
    return rtc


def test_acknowledged_alarm_stays_clear(rtc):
    for _ in range(50):
        assert _tick(rtc, 1) is False
    assert rtc.read_reg(TIME) == 1053


def test_unacknowledged_alarm_stays_set():
    rtc = RTCModule()
    rtc.write_reg(TIME, 10)
    rtc.write_reg(ALARM, 11)
    rtc.write_reg(CTRL, RUN_AND_ALARM)
    assert _tick(rtc, 20) is True


def test_new_alarm_time_arms_it_again(rtc):
    rtc.write_reg(ALARM, 1010)
    assert _tick(rtc, 6) is False
    assert _tick(rtc, 1) is True


def test_new_alarm_time_assigned_from_python_arms_it_again(rtc):
    rtc.alarm_time = 1005
    assert _tick(rtc, 2) is True


def test_reenabling_arms_a_past_alarm(rtc):
    rtc.write_reg(CTRL, 0b100)
    assert _tick(rtc, 3) is False
    rtc.write_reg(CTRL, RUN_AND_ALARM)
    assert _tick(rtc, 1) is True


def test_setting_the_clock_back_arms_it_again(rtc):
    rtc.write_reg(TIME, 1000)
    assert _tick(rtc, 2) is False
    assert _tick(rtc, 1) is True
