# SPDX-License-Identifier: MIT
"""The pitot tube measures the airspeed of the tunnel."""

import random

import pytest

from eosim.engine.native.simulators import SimulatorFactory


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _sim(seed=0):
    random.seed(seed)
    return SimulatorFactory.create("aerodynamics", FakeVM())


def _run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()
    return sim.state


@pytest.mark.parametrize("scenario,speed", [("wind_tunnel_test", 50), ("airfoil_sweep", 30)])
def test_pitot_airspeed_matches_the_tunnel(scenario, speed):
    sim = _sim()
    state = _run(sim, 50, scenario)
    pitot = sim.vm.peripherals["pitot"]
    assert pitot.indicated_airspeed_mps == pytest.approx(state["airspeed_mps"], abs=0.5)
    assert pitot.read_reg(0x08) == pytest.approx(speed * 1000, abs=2000)


def test_pressure_difference_is_the_dynamic_pressure():
    sim = _sim()
    state = _run(sim, 50, "wind_tunnel_test")
    pitot = sim.vm.peripherals["pitot"]
    difference = pitot.total_pressure_pa - pitot.static_pressure_pa
    assert difference == pytest.approx(state["dynamic_pressure_pa"], abs=0.1)


def test_a_tunnel_that_is_off_has_no_pressure_difference():
    sim = _sim()
    _run(sim, 500)
    pitot = sim.vm.peripherals["pitot"]
    assert pitot.total_pressure_pa == pitot.static_pressure_pa
