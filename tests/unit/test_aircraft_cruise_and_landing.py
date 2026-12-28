# SPDX-License-Identifier: MIT
"""Regression tests: cruise reaches its targets (#459) and landing touches down (#232)."""

import random

import pytest

from eosim.engine.native.simulators.aircraft import AircraftSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def make(seed=1):
    random.seed(seed)
    sim = AircraftSimulator(FakeVM())
    sim.setup()
    return sim


def run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()


def test_cruise_captures_its_altitude_and_airspeed():
    sim = make()
    run(sim, 25000, "cruise")
    cfg = sim.SCENARIOS["cruise"]
    for _ in range(500):
        sim.tick()
        assert sim.state["altitude_ft"] == pytest.approx(cfg["altitude_ft"], abs=20)
        assert sim.state["airspeed_kts"] == pytest.approx(cfg["airspeed_kts"], abs=2)
    assert sim.state["throttle_pct"] < 100
    assert abs(sim.state["vs_fpm"]) < 10


@pytest.mark.parametrize("before, ticks", [("takeoff", 600), ("approach", 20000)])
def test_landing_flares_and_touches_down(before, ticks):
    sim = make()
    run(sim, ticks, before)
    start = sim.state["altitude_ft"]
    assert start > 100
    sim.load_scenario("landing")
    altitudes, touchdown_sink = [], None
    for _ in range(9000):
        sim.tick()
        altitudes.append(sim.state["altitude_ft"])
        if altitudes[-1] == 0 and touchdown_sink is None:
            touchdown_sink = sim.state["vs_fpm"]
    assert touchdown_sink is not None, "never touched down"
    assert -100 < touchdown_sink <= 0  # flared: the descent is over 300 fpm
    first = altitudes.index(0)
    assert set(altitudes[first:]) == {0}, "left the runway again"
    assert sim.state["pitch_deg"] == 0
    assert sim.state["throttle_pct"] == 0
    assert sim.state["gear_down"] is True


def test_values_written_to_the_state_take_effect():
    sim = make()
    sim.state["altitude_ft"] = 5000
    sim.state["airspeed_kts"] = 200
    sim.tick()
    assert sim.state["altitude_ft"] == 5000
    assert 195 < sim.state["airspeed_kts"] <= 200
