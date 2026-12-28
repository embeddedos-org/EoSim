# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""TimerDevice divides its tick by the prescaler register."""

import pytest

from eosim.engine.native.peripherals import TimerDevice


def _timer(reload, prescaler):
    timer = TimerDevice()
    timer.write_reg(0x08, prescaler)
    timer.write_reg(0x00, reload)
    timer.write_reg(0x04, 0b11)
    return timer


@pytest.mark.parametrize("prescaler", [1, 2, 8])
def test_period_is_reload_times_prescaler(prescaler):
    timer = _timer(5, prescaler)
    fired = []
    timer.on_irq = lambda: fired.append(tick)
    for tick in range(1, 5 * prescaler * 3 + 1):
        timer.tick()
    period = 5 * prescaler
    assert fired == [period, 2 * period, 3 * period]


def test_counter_holds_between_prescaled_ticks():
    timer = _timer(10, 4)
    counts = []
    for _ in range(8):
        timer.tick()
        counts.append(timer.read_reg(0x00))
    assert counts == [10, 10, 10, 9, 9, 9, 9, 8]


@pytest.mark.parametrize("offset, value", [(0x00, 10), (0x08, 4)])
def test_reprogramming_starts_a_full_prescaler_period(offset, value):
    timer = _timer(10, 4)
    for _ in range(3):
        timer.tick()
    timer.write_reg(offset, value)
    for _ in range(3):
        timer.tick()
    assert timer.counter == 10
    timer.tick()
    assert timer.counter == 9
