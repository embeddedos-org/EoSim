# SPDX-License-Identifier: MIT
"""Regression tests: a drone told to hold level stays level (#379)."""

import random

import pytest

from eosim.engine.native.simulators.drone import DroneSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def make(seed=1):
    random.seed(seed)
    sim = DroneSimulator(FakeVM())
    sim.setup()
    return sim


def run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()


@pytest.mark.parametrize("mode", ["STABILIZE", "LOITER"])
@pytest.mark.parametrize("seed", range(5))
def test_level_hold_stays_within_a_few_degrees(mode, seed):
    sim = make(seed)
    sim.set_flight_mode(mode)
    rolls, pitches = [], []
    for _ in range(3000):
        sim.tick()
        rolls.append(sim.state["roll_deg"])
        pitches.append(sim.state["pitch_deg"])
    assert max(map(abs, rolls)) < 5
    assert max(map(abs, pitches)) < 5
    assert abs(sum(rolls[-1000:]) / 1000) < 0.2


def test_roll_disturbance_is_corrected():
    sim = make()
    sim.set_flight_mode("STABILIZE")
    run(sim, 10)
    sim.state["roll_deg"] = 20.0
    esc = sim.vm.peripherals["esc0"]
    sim.tick()
    # roll_deg is positive when motor 0 outpulls motor 1: the correction is
    # the other way round.
    assert esc.throttle[0] < esc.throttle[1]
    run(sim, 40)
    assert abs(sim.state["roll_deg"]) < 5


def test_loiter_advances_each_attitude_loop_once_per_tick():
    sim = make()
    sim.set_flight_mode("LOITER")
    sim.state["roll_deg"] = -10.0
    sim.tick()
    assert sim._pid_roll["integral"] == pytest.approx(10.0 * 0.01)
