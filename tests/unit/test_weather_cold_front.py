# SPDX-License-Identifier: MIT
"""The cold_front scenario applies its pressure and temperature drop rates."""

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
    return SimulatorFactory.create("weather", FakeVM())


def _run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()
    return sim.state


def test_the_front_drops_pressure_and_temperature():
    state = _run(_sim(), 100, "cold_front")
    # 40 ticks at 0.5 hPa and 0.1 degC a tick, from 1013.25 hPa and 20 degC.
    assert state["pressure_hpa"] == pytest.approx(993.25, abs=1.0)
    assert state["temperature_c"] == pytest.approx(16.0, abs=1.0)


def test_the_front_passes():
    sim = _sim()
    after = _run(sim, 100, "cold_front")["pressure_hpa"]
    assert _run(sim, 500)["pressure_hpa"] == pytest.approx(after, abs=2.0)


def test_loading_alone_changes_nothing():
    sim = _sim()
    sim.load_scenario("cold_front")
    assert sim.vm.peripherals["station"].pressure_hpa == 1013.25


def test_other_scenarios_have_no_front():
    assert _run(_sim(), 100, "clear_sky")["pressure_hpa"] == pytest.approx(1023, abs=1.0)
