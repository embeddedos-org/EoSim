# SPDX-License-Identifier: MIT
"""The jamming alert ends with the jamming."""

import random

from eosim.engine.native.simulators import SimulatorFactory


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _sim(seed=0):
    random.seed(seed)
    return SimulatorFactory.create("defense", FakeVM())


def _run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()
    return sim.state


def test_the_threat_ends_when_the_radio_has_hopped():
    sim = _sim()
    state = _run(sim, 15, "jamming_response")
    assert (state["jamming_detected"], state["threat_level"]) == (True, "red")
    state = _run(sim, 20)
    assert (state["jamming_detected"], state["threat_level"]) == (False, "green")


def test_leaving_the_scenario_ends_the_jamming():
    sim = _sim()
    _run(sim, 15, "jamming_response")
    state = _run(sim, 1, "comms_relay")
    assert (state["jamming_detected"], state["threat_level"]) == (False, "green")


def test_a_threat_from_elsewhere_is_kept():
    sim = _sim()
    sim.state["threat_level"] = "red"
    assert _run(sim, 1, "comms_relay")["threat_level"] == "red"
