# SPDX-License-Identifier: MIT
"""The frame rate follows the current load, not every collision since the start."""

import random

from eosim.engine.native.simulators import SimulatorFactory


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _sim(seed=0):
    random.seed(seed)
    return SimulatorFactory.create("gaming", FakeVM())


def _run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()
    return sim.state


def test_an_idle_world_keeps_its_frame_rate():
    sim = _sim()
    _run(sim, 2000)
    rates = [_run(sim, 1)["fps"] for _ in range(100)]
    assert min(rates) > 45


def test_entities_still_cost_frames():
    sim = _sim()
    _run(sim, 50, "stress_test")
    rates = [_run(sim, 1)["fps"] for _ in range(100)]
    assert 20 < sum(rates) / len(rates) < 40  # 60 - 0.3 for each of 100 entities


def test_collisions_in_a_tick_cost_frames():
    sim = _sim()
    _run(sim, 1)
    sim.vm.peripherals["physics"].collision_count += 300
    assert _run(sim, 1)["fps"] < 40
    assert _run(sim, 1)["fps"] > 45


def test_the_collision_total_is_still_reported():
    sim = _sim()
    assert _run(sim, 200)["collision_count"] == sim.vm.peripherals["physics"].collision_count > 0
