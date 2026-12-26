# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests: an obstacle in front of the logistics robot stops it (#184)."""

import random

from eosim.engine.native.simulators.logistics import LogisticsSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _picking(seed=1, ticks=20):
    random.seed(seed)
    sim = LogisticsSimulator(FakeVM())
    sim.setup()
    sim.load_scenario("pick_and_place")
    for _ in range(ticks):
        sim.tick()
    return sim


def test_an_obstacle_stops_picking_and_movement():
    sim = _picking()
    assert sim.get_state()["obstacle_stop"] is False
    sim.vm.peripherals["prox0"].distance_cm = 5
    before = sim.get_state()
    for _ in range(20):
        sim.tick()
        state = sim.get_state()
        assert state["obstacle_stop"] is True
        assert state["items_processed"] == before["items_processed"]
        assert state["robot_position_x"] == before["robot_position_x"]
    assert sim.get_state()["throughput_per_hour"] < before["throughput_per_hour"]


def test_the_stop_takes_effect_in_the_tick_the_obstacle_is_seen():
    # Tick 10 of the cycle is the pick: put the obstacle there.
    sim = _picking(ticks=10)
    items = sim.get_state()["items_processed"]
    sim.vm.peripherals["prox0"].distance_cm = 5
    sim.tick()
    assert sim.get_state()["obstacle_stop"] is True
    assert sim.get_state()["items_processed"] == items


def test_the_robot_resumes_when_the_path_clears():
    sim = _picking()
    sim.vm.peripherals["prox0"].distance_cm = 5
    for _ in range(20):
        sim.tick()
    stopped = sim.get_state()
    sim.vm.peripherals["prox0"].distance_cm = 300
    for _ in range(20):
        sim.tick()
    state = sim.get_state()
    assert state["obstacle_stop"] is False
    assert state["items_processed"] == stopped["items_processed"] + 1


def test_a_clear_path_does_not_stop_the_robot():
    """With nothing in front the pick-and-place cycle runs as before."""
    sim = _picking(ticks=40)
    state = sim.get_state()
    assert state["obstacle_stop"] is False
    assert state["items_processed"] == 2
