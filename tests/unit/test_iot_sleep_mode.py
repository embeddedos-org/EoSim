# SPDX-License-Identifier: MIT
"""The IoT device is awake once it leaves low_power_sleep."""

import random

import pytest

from eosim.engine.native.simulators import SimulatorFactory


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _sim(seed=0):
    random.seed(seed)
    return SimulatorFactory.create("iot_sensor", FakeVM())


def _run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()
    return sim.state


@pytest.mark.parametrize(
    "scenario", ["sensor_cycle", "mqtt_publish", "multi_sensor", "ble_pairing"]
)
def test_the_next_scenario_is_awake(scenario):
    sim = _sim()
    assert _run(sim, 5, "low_power_sleep")["sleep_mode"] is True
    assert _run(sim, 50, scenario)["sleep_mode"] is False


def test_low_power_sleep_still_sleeps():
    sim = _sim()
    _run(sim, 5, "low_power_sleep")
    assert _run(sim, 5, "low_power_sleep")["sleep_mode"] is True


def test_an_unknown_scenario_does_not_wake_it():
    sim = _sim()
    _run(sim, 5, "low_power_sleep")
    assert _run(sim, 5, "no_such_scenario")["sleep_mode"] is True
