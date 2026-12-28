# SPDX-License-Identifier: MIT
"""The recovery after a flash crash ends at the price before the crash."""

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
    return SimulatorFactory.create("finance", FakeVM())


def _run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()
    return sim.state


@pytest.mark.parametrize("seed", range(5))
def test_the_price_recovers_and_stops_there(seed):
    sim = _sim(seed)
    before = _run(sim, 100, "flash_crash")["price"]
    assert _run(sim, 1)["price"] < before * 0.9
    recovered = _run(sim, 250)["price"]
    assert recovered > before * 0.95
    assert _run(sim, 2000)["price"] < before * 2


def test_the_drift_from_before_the_crash_returns():
    sim = _sim()
    market = sim.vm.peripherals["market"]
    drift = market._drift
    _run(sim, 160, "flash_crash")
    assert market._drift > drift
    _run(sim, 500)
    assert market._drift == drift


def test_loading_another_scenario_ends_the_recovery():
    sim = _sim()
    market = sim.vm.peripherals["market"]
    drift = market._drift
    _run(sim, 160, "flash_crash")
    assert market._drift > drift
    sim.load_scenario("monte_carlo_risk")
    assert market._drift == drift
