# SPDX-License-Identifier: MIT
"""Regression tests: the eclipse_power scenario starts an eclipse."""
import random

import pytest

from eosim.engine.native.simulators.satellite import SatelliteSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _satellite(seed, ticks_before=0):
    random.seed(seed)
    sim = SatelliteSimulator(FakeVM())
    sim.setup()
    for _ in range(ticks_before):
        sim.tick()
    return sim


# Loaded at the start of a run, and part-way through an orbit, before and
# after the satellite's own eclipse window.
@pytest.mark.parametrize("ticks_before", [0, 1, 1000, 4000, 5399])
@pytest.mark.parametrize("seed", range(4))
def test_eclipse_power_runs_on_battery_through_an_eclipse(seed, ticks_before):
    sim = _satellite(seed, ticks_before)
    sim.load_scenario("eclipse_power")
    soc_at_entry = sim.vm.peripherals["bms0"].soc_percent

    for _ in range(100):
        sim.tick()
        assert sim.state["in_eclipse"] is True
        assert sim.state["mode"] == "ECLIPSE"
        assert sim.state["solar_power_w"] == 0

    assert sim.vm.peripherals["bms0"].soc_percent < soc_at_entry


@pytest.mark.parametrize("seed", range(4))
def test_eclipse_power_returns_to_nominal_when_the_eclipse_ends(seed):
    sim = _satellite(seed)
    sim.load_scenario("eclipse_power")
    ticks = 0
    while sim.state["mode"] == "ECLIPSE" and ticks < 5400:
        sim.tick()
        ticks += 1
    # The eclipse is the last third of the 5400-tick orbit.
    assert ticks == 1800
    assert sim.state["mode"] == "NOMINAL"
    assert sim.state["in_eclipse"] is False
    assert sim.state["solar_power_w"] > 0


def test_other_scenarios_keep_the_orbit_from_tick_count():
    sim = _satellite(0)
    sim.load_scenario("ground_pass")
    for _ in range(3601):
        sim.tick()
    assert sim.state["in_eclipse"] is True       # orbit position 3601


def test_reset_puts_the_orbit_back_at_its_start():
    sim = _satellite(0)
    sim.load_scenario("eclipse_power")
    sim.tick()
    assert sim.state["in_eclipse"] is True
    sim.reset()
    sim.setup()
    sim.tick()
    assert sim.state["in_eclipse"] is False      # orbit position 1
