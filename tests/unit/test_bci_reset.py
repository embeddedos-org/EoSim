# SPDX-License-Identifier: MIT
"""reset() ends the BCI scenario, including its test tone."""

import random

from eosim.engine.native.simulators import SimulatorFactory


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _sim(seed=0):
    random.seed(seed)
    return SimulatorFactory.create("bci", FakeVM())


def _run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()
    return sim.state


def _channel(sim, channel=0, ticks=128):
    _run(sim, ticks)
    return [s["channels"][channel] for s in sim.get_signal()["samples"]]


def test_reset_stops_the_alpha_tone():
    sim = _sim()
    noise_only = _channel(sim)
    sim.reset()
    sim.load_scenario("alpha_burst")
    assert _channel(sim) != noise_only
    sim.reset()
    assert _channel(sim) == noise_only


def test_reset_clears_the_scenario_name():
    sim = _sim()
    _run(sim, 10, "alpha_burst")
    sim.reset()
    assert sim.scenario == ""
    assert sim.state["scenario"] == ""


def test_alpha_burst_can_be_loaded_again_after_reset():
    sim = _sim()
    sim.load_scenario("alpha_burst")
    first = _channel(sim)
    sim.reset()
    sim.load_scenario("alpha_burst")
    assert _channel(sim) == first
