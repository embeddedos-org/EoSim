# SPDX-License-Identifier: MIT
"""cooling_cycle has something to cool."""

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
    return SimulatorFactory.create("hvac_controller", FakeVM())


def _run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()
    return sim.state


def test_the_compressor_cools_the_room_to_the_target():
    sim = _sim()
    state = _run(sim, 1, "cooling_cycle")
    assert state["compressor_on"] is True
    assert state["room_temp_c"] > 25
    state = _run(sim, 300)
    assert state["room_temp_c"] == pytest.approx(22, abs=0.5)
    assert state["energy_kwh"] > 0


def test_a_room_that_is_already_warm_keeps_its_temperature():
    sim = _sim()
    sim.state["room_temp_c"] = 35.0
    assert _run(sim, 1, "cooling_cycle")["room_temp_c"] == pytest.approx(34.9, abs=0.2)


def test_heating_is_unchanged():
    sim = _sim()
    assert _run(sim, 1, "heating_cycle")["room_temp_c"] == pytest.approx(18.1, abs=0.2)
