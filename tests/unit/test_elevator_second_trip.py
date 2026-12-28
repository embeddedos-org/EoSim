# SPDX-License-Identifier: MIT
"""Regression tests: normal_operation serves a trip when the doors were left open."""

import random

import pytest

from eosim.engine.native.simulators.elevator import ElevatorSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def make(seed=1):
    random.seed(seed)
    sim = ElevatorSimulator(FakeVM())
    sim.setup()
    return sim


def run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()


@pytest.mark.parametrize("seed", range(10))
@pytest.mark.parametrize("before", ["normal_operation", "overload"])
def test_trip_after_doors_were_left_open_arrives(before, seed):
    sim = make(seed)
    run(sim, 200, before)
    assert sim.state["door_state"] == "open"
    run(sim, 200, "normal_operation")
    assert sim.state["current_floor"] == sim.state["target_floor"]
    assert sim.state["door_state"] == "open"


def test_car_moves_only_with_its_doors_closed():
    sim = make(2)
    run(sim, 200, "normal_operation")
    sim.load_scenario("normal_operation")
    moved = False
    for _ in range(200):
        floor = sim.state["current_floor"]
        sim.tick()
        if sim.state["current_floor"] != floor:
            moved = True
            assert sim.state["door_state"] == "closed"
    assert moved
