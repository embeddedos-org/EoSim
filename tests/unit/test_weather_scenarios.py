# SPDX-License-Identifier: MIT
"""Regression test: weather scenarios set the conditions they name.

tick() reads every reading back from the station and anemometer
peripherals. load_scenario() used to record only the scenario name, so
"hurricane" still read 1013 hPa and 5 m/s.
"""

import random

import pytest

from eosim.engine.native.simulators.weather import WeatherSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


# scenario key -> state key, with the tolerance after 50 ticks of sensor noise
# (per tick: gauss 0.02 degC, 0.1 %RH, 0.01 hPa, 0.2 m/s; > 6 sigma).
CHECKS = {
    "temp_c": ("temperature_c", 1.0),
    "humidity": ("humidity_pct", 5.0),
    "pressure_hpa": ("pressure_hpa", 1.0),
    "wind_speed_mps": ("wind_speed_mps", 10.0),
}

FIXED = [name for name, cfg in WeatherSimulator.SCENARIOS.items() if set(cfg) & set(CHECKS)]


def _run(scenario, seed, ticks=50):
    random.seed(seed)
    sim = WeatherSimulator(FakeVM())
    sim.setup()
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()
    return sim


def test_fixed_scenarios_listed():
    assert FIXED == ["clear_sky", "thunderstorm", "hurricane", "fog_formation"]


@pytest.mark.parametrize("seed", range(50))
@pytest.mark.parametrize("scenario", FIXED)
def test_scenario_sets_its_conditions(scenario, seed):
    cfg = WeatherSimulator.SCENARIOS[scenario]
    sim = _run(scenario, seed)
    for key, (state_key, tol) in CHECKS.items():
        if key in cfg:
            assert sim.state[state_key] == pytest.approx(cfg[key], abs=tol), (key, sim.state)


@pytest.mark.parametrize("seed", range(20))
def test_unnamed_conditions_and_no_scenario_unchanged(seed):
    # No scenario: the setup() defaults, plus noise.
    sim = _run("", seed)
    assert sim.state["pressure_hpa"] == pytest.approx(1013.25, abs=1.0)
    assert sim.state["wind_speed_mps"] == pytest.approx(5.0, abs=10.0)
    # clear_sky names no wind speed, so the anemometer keeps its own.
    sim = _run("clear_sky", seed)
    assert sim.state["wind_speed_mps"] == pytest.approx(5.0, abs=10.0)
    # cold_front names only rates; nothing is set when it loads.
    sim = _run("cold_front", seed, ticks=0)
    assert sim.state["pressure_hpa"] == pytest.approx(1013.25, abs=1.0)
    assert sim.state["temperature_c"] == pytest.approx(20.0, abs=1.0)
