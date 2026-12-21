# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""IMUSensor acceleration stays around its set value instead of random-walking (#286)."""

import random

import pytest

from eosim.engine.native.peripherals.sensors import IMUSensor


@pytest.mark.parametrize("seed", range(5))
def test_resting_imu_stays_near_gravity(seed):
    random.seed(seed)
    imu = IMUSensor()
    worst = 0.0
    for _ in range(10000):
        imu.simulate_tick()
        worst = max(worst, abs(imu.accel[0]), abs(imu.accel[1]), abs(imu.accel[2] - 9.81))
    # Per-tick noise has sigma 0.02 m/s^2; 0.15 is over 7 sigma.
    assert worst < 0.15


def test_set_accel_holds_after_many_ticks():
    random.seed(1)
    imu = IMUSensor()
    imu.set_accel(1.5, -2.0, 9.5)
    for _ in range(5000):
        imu.simulate_tick()
    assert imu.accel == pytest.approx([1.5, -2.0, 9.5], abs=0.15)
    assert imu.read_reg(0x08) == pytest.approx(9500, abs=150)


def test_mean_reading_is_the_set_value():
    random.seed(2)
    imu = IMUSensor()
    total = [0.0, 0.0, 0.0]
    n = 5000
    for _ in range(n):
        imu.simulate_tick()
        for i in range(3):
            total[i] += imu.accel[i]
    assert [t / n for t in total] == pytest.approx([0.0, 0.0, 9.81], abs=0.005)


def test_direct_assignment_becomes_the_new_set_value():
    random.seed(3)
    imu = IMUSensor()
    for _ in range(10):
        imu.simulate_tick()
    imu.accel = [0.0, 0.0, 20.0]
    for _ in range(5000):
        imu.simulate_tick()
    assert imu.accel[2] == pytest.approx(20.0, abs=0.15)


def test_reading_is_noisy():
    """Guard: the accelerometer still carries noise (passes before and after the fix)."""
    random.seed(4)
    imu = IMUSensor()
    seen = set()
    for _ in range(20):
        imu.simulate_tick()
        seen.add(imu.accel[2])
    assert len(seen) == 20
