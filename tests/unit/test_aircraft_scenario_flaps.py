# SPDX-License-Identifier: MIT
"""Regression test: takeoff and approach keep the flaps they start with.

tick() reads flaps_deg back from servo channel 3. load_scenario() used to
write only the state value, so the first tick put the flaps back to 0.
"""

import random

import pytest

from eosim.engine.native.simulators.aircraft import AircraftSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _run(scenario, seed, ticks):
    random.seed(seed)
    sim = AircraftSimulator(FakeVM())
    sim.setup()
    sim.load_scenario(scenario)
    flaps = []
    for _ in range(ticks):
        sim.tick()
        flaps.append(sim.state["flaps_deg"])
    return sim, flaps


@pytest.mark.parametrize("seed", range(100))
@pytest.mark.parametrize("scenario,expected", [("takeoff", 10), ("approach", 20)])
def test_scenario_flaps_survive_ticks(scenario, expected, seed):
    sim, flaps = _run(scenario, seed, ticks=300)
    assert sim.state["flaps_deg"] == expected
    assert flaps == [expected] * len(flaps)


@pytest.mark.parametrize("seed", range(20))
def test_other_scenarios_unchanged(seed):
    # landing still lowers the flaps through the servo, to 30 degrees.
    sim, flaps = _run("landing", seed, ticks=300)
    assert flaps[0] < 1
    assert flaps[-1] == 30
    # cruise leaves the flaps up.
    sim, flaps = _run("cruise", seed, ticks=100)
    assert max(flaps) == 0
