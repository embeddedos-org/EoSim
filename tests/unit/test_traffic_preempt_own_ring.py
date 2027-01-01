# SPDX-License-Identifier: MIT
"""Regression tests: pre-emption for the ring that is already being served (#332)."""

import random

import pytest

from eosim.engine.native.simulators.traffic import TrafficSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def make(seed=1):
    random.seed(seed)
    sim = TrafficSimulator(FakeVM())
    sim.setup()
    return sim


def run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()


def phases_after_request(sim, ring, ticks):
    sim.request_emergency(ring)
    phases = []
    for _ in range(ticks):
        sim.tick()
        phases.append(sim.state["phase"])
    return phases


@pytest.mark.parametrize("ring", ["ns", "ew"])
def test_ring_with_the_green_keeps_it(ring):
    sim = make()
    while sim.state["phase"] != "green_" + ring or sim.tick_count < 5:
        sim.tick()
    assert phases_after_request(sim, ring, 10) == ["emergency_" + ring] * 10


@pytest.mark.parametrize("ring", ["ns", "ew"])
@pytest.mark.parametrize("shown", [1, 2, 3])
def test_ring_in_yellow_finishes_its_yellow(ring, shown):
    sim = make()
    while sim.state["phase"] != "yellow_" + ring:
        sim.tick()
    run(sim, shown - 1)
    yellow, all_red = sim.state["yellow_time_s"], sim.state["all_red_time_s"]
    expected = ["yellow_" + ring] * (yellow - shown) + ["all_red"] * all_red
    expected += ["emergency_" + ring]
    assert phases_after_request(sim, ring, len(expected)) == expected


def test_switching_the_request_to_the_ring_being_cleared_finishes_its_yellow():
    sim = make()
    run(sim, 5)
    assert phases_after_request(sim, "ew", 1) == ["yellow_ns"]
    expected = ["yellow_ns", "yellow_ns", "all_red", "all_red", "emergency_ns"]
    assert phases_after_request(sim, "ns", 5) == expected


def test_random_requests_never_shorten_a_yellow_or_drop_a_green():
    sim = make(3)
    rng = random.Random(7)
    previous, yellow_run = sim.state["phase"], 0
    for _ in range(5000):
        roll = rng.random()
        if roll < 0.05:
            sim.request_emergency(rng.choice(["ns", "ew"]))
        elif roll < 0.08:
            sim.clear_emergency()
        sim.tick()
        phase = sim.state["phase"]
        assert sim.conflicting_greens(sim.state["signals"]) == []
        if previous.startswith("yellow_") and phase != previous:
            assert yellow_run >= sim.state["yellow_time_s"], (previous, phase)
        if previous.startswith(("green_", "emergency_")) and phase == "all_red":
            raise AssertionError(f"{previous} went to all_red without a yellow")
        yellow_run = yellow_run + 1 if phase == previous else 1
        previous = phase
