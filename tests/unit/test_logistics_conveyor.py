# SPDX-License-Identifier: MIT
"""Regression tests: the conveyor stops when a conveyor scenario is replaced."""

import random

import pytest

from eosim.engine.native.simulators.logistics import LogisticsSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def make(seed=1):
    random.seed(seed)
    sim = LogisticsSimulator(FakeVM())
    sim.setup()
    return sim


def run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()


@pytest.mark.parametrize("belt", ["sorting", "conveyor_routing"])
def test_pick_and_place_counts_only_its_own_items(belt):
    sim = make()
    run(sim, 10, belt)
    assert sim.state["conveyor_speed_mps"] > 0
    before = sim.state["items_processed"]
    run(sim, 200, "pick_and_place")
    # One pick per 20-tick cycle.
    assert sim.state["items_processed"] - before == 10
    assert sim.state["conveyor_speed_mps"] == 0


def test_inventory_count_processes_no_items_after_sorting():
    sim = make()
    run(sim, 10, "sorting")
    before = sim.state["items_processed"]
    run(sim, 200, "inventory_count")
    assert sim.state["items_processed"] == before


def test_reloading_sorting_keeps_the_belt_running():
    sim = make()
    run(sim, 10, "sorting")
    run(sim, 1, "sorting")
    assert sim.state["conveyor_speed_mps"] == 1.5
