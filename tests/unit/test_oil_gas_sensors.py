# SPDX-License-Identifier: MIT
"""The pipeline sensors measure the pipeline."""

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
    return SimulatorFactory.create("pipeline_scada", FakeVM())


def _run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()
    return sim.state


def _check(sim):
    psi = sim.state["pressure_psi"]
    assert sim.vm.peripherals["pressure0"].pressure_kpa == pytest.approx(psi * 6.894757)
    assert sim.vm.peripherals["temp0"].temperature == sim.state["temperature_c"]


def test_sensors_agree_with_the_state():
    sim = _sim()
    _run(sim, 1)
    _check(sim)
    _run(sim, 100, "wellhead_control")
    _check(sim)


def test_a_pressure_change_reaches_the_register():
    sim = _sim()
    _run(sim, 1)
    register = sim.vm.peripherals["pressure0"].read_reg(0x00)  # Pa
    assert register == pytest.approx(1200 * 6894.757, rel=0.05)
    _run(sim, 10, "wellhead_control")
    assert sim.vm.peripherals["pressure0"].read_reg(0x00) > register * 1.5


def test_sensor_range_covers_the_line():
    assert _sim().vm.peripherals["pressure0"].range_kpa >= 3000 * 6.894757  # the state's limit
