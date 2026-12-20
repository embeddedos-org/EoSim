# SPDX-License-Identifier: MIT
"""Regression test: the sports simulator's cadence falls to 0 when the athlete stops.

tick() updated cadence_rpm only while speed_mps was above 0, so after a
sprint the biometric_monitor scenario (speed 0) kept reporting the last
sprint cadence, about 270 rpm, for an athlete standing still. The step
count, which has the same guard, did stop.
"""

import random

import pytest

from eosim.engine.native.simulators.sports import SportsSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _sim(seed):
    random.seed(seed)
    sim = SportsSimulator(FakeVM())
    sim.setup()
    return sim


@pytest.mark.parametrize("seed", range(50))
def test_cadence_is_zero_once_the_athlete_stops(seed):
    sim = _sim(seed)
    sim.load_scenario("sprint_tracking")
    for _ in range(30):
        sim.tick()
    assert sim.state["cadence_rpm"] > 0
    steps = sim.state["steps"]
    sim.load_scenario("biometric_monitor")
    for _ in range(20):
        sim.tick()
        assert sim.state["speed_mps"] == 0
        assert sim.state["cadence_rpm"] == 0
    # Steps already stopped at speed 0; the cadence now agrees with them.
    assert sim.state["steps"] == steps


@pytest.mark.parametrize("seed", range(50))
@pytest.mark.parametrize("scenario", ["sprint_tracking", "endurance_test"])
def test_cadence_follows_speed_while_moving(seed, scenario):
    sim = _sim(seed)
    sim.load_scenario(scenario)
    for _ in range(30):
        sim.tick()
        assert sim.state["speed_mps"] > 0
        assert sim.state["cadence_rpm"] == int(sim.state["speed_mps"] * 30)


def test_cadence_starts_at_zero_with_no_scenario():
    sim = _sim(0)
    for _ in range(10):
        sim.tick()
    assert sim.state["speed_mps"] == 0
    assert sim.state["cadence_rpm"] == 0
    assert sim.state["steps"] == 0
