# SPDX-License-Identifier: MIT
"""Weather scenarios set the visibility, rain and cloud cover their names promise."""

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


def test_fog_has_fog_visibility():
    assert _run(_sim(), 20, "fog_formation")["visibility_km"] < 1.0  # the definition of fog


@pytest.mark.parametrize("scenario", ["thunderstorm", "hurricane"])
def test_storms_have_heavy_rain_and_cloud(scenario):
    state = _run(_sim(), 20, scenario)
    assert state["precipitation_mm_hr"] > 7.6  # the usual lower limit of "heavy"
    assert state["cloud_cover_pct"] > 80


@pytest.mark.parametrize("before", ["fog_formation", "thunderstorm", "hurricane"])
def test_clear_sky_clears_the_weather_before_it(before):
    sim = _sim()
    _run(sim, 20, before)
    state = _run(sim, 20, "clear_sky")
    assert state["visibility_km"] >= 10
    assert state["precipitation_mm_hr"] == 0
    assert state["cloud_cover_pct"] < 20


def test_no_scenario_keeps_the_defaults():
    state = _run(_sim(), 20)
    assert (state["visibility_km"], state["precipitation_mm_hr"]) == (10.0, 0.0)
