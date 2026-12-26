# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression test: the primary-loop pressure sensor reads the loop pressure (#259).

setup() sizes pressure0 for the 15.5 MPa primary loop (20000 kPa range), but
tick() never wrote the state's pressure_mpa to it, so the sensor read
atmospheric pressure (about 101.3 kPa) and did not see the coolant-loss
depressurisation.
"""

import random

import pytest

from eosim.engine.native.simulators.nuclear import NuclearSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _sim():
    random.seed(1)
    sim = NuclearSimulator(FakeVM())
    sim.setup()
    return sim


def test_sensor_reads_the_primary_loop_pressure():
    sim = _sim()
    sim.tick()
    sensor = sim.vm.peripherals["pressure0"]
    assert sim.state["pressure_mpa"] == 15.5
    assert sensor.pressure_kpa == pytest.approx(15500)
    assert sensor.read_reg(0x00) == 15500 * 1000


def test_sensor_follows_coolant_loss_depressurisation():
    sim = _sim()
    sim.load_scenario("coolant_loss")
    sensor = sim.vm.peripherals["pressure0"]
    for _ in range(40):
        sim.tick()
        assert sensor.pressure_kpa == pytest.approx(sim.state["pressure_mpa"] * 1000)
    assert sim.state["pressure_mpa"] == 0
    assert sensor.read_reg(0x00) == 0
