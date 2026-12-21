# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""TemperatureSensor drift stays near the set temperature (#257)."""

import random

import pytest

from eosim.engine.native.peripherals.sensors import TemperatureSensor
from eosim.engine.native.simulators.medical import MedicalSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


@pytest.mark.parametrize("seed", range(10))
def test_set_temperature_holds_within_one_degree(seed):
    random.seed(seed)
    t = TemperatureSensor()
    t.set_value(36.8)
    for _ in range(5000):
        t.simulate_tick()
        assert abs(t.temperature - 36.8) < 1.0


@pytest.mark.parametrize("seed", range(10))
def test_direct_assignment_moves_the_set_temperature(seed):
    random.seed(seed)
    t = TemperatureSensor()
    for _ in range(100):
        t.simulate_tick()
    t.temperature = 60.0
    for _ in range(2000):
        t.simulate_tick()
    assert abs(t.temperature - 60.0) < 1.0


def test_set_value_reads_back_exactly_after_ticks():
    """Guard: set_value() already read back exactly before the fix; it must still."""
    random.seed(3)
    t = TemperatureSensor()
    for _ in range(500):
        t.simulate_tick()
    t.set_value(-10.25)
    assert t.temperature == -10.25
    assert t.read_reg(0x00) == (-1025) & 0xFFFFFFFF


def test_clamped_sensor_returns_to_its_set_temperature():
    """Clamping must not shift the set temperature: once the drift that pushed
    the reading past max_c dies away, the reading returns to the set value."""
    random.seed(0)
    t = TemperatureSensor(min_c=0, max_c=10)
    t.set_value(9.9)
    t._drift = 2.0
    t.simulate_tick()
    assert t.temperature == 10
    t._drift = 0.0
    random.seed(0)
    t.simulate_tick()
    assert abs(t.temperature - 9.9) < 0.05


@pytest.mark.parametrize("seed", range(20))
def test_stable_patient_raises_no_temperature_alarm(seed):
    random.seed(seed)
    s = MedicalSimulator(FakeVM())
    s.setup()
    s.load_scenario("normal_monitoring")
    for _ in range(1000):
        s.tick()
    assert abs(s.state["temperature"] - 36.8) < 1.0
    assert s.state["alarm"] not in ("TEMP_WARNING", "HIGH_TEMP")
