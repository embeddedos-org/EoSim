# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""The aerodynamics turbulence_analysis scenario applies its turbulence intensity (#229)."""

import random
import statistics

import pytest

from eosim.engine.native.simulators.aerodynamics import AerodynamicsSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


@pytest.fixture
def sim():
    random.seed(1)
    s = AerodynamicsSimulator(FakeVM())
    s.setup()
    return s


def readings(sim, scenario, ticks=500):
    sim.load_scenario(scenario)
    values = []
    for _ in range(ticks):
        sim.tick()
        values.append(sim.state["turbulence_intensity"])
    return values


def test_turbulence_analysis_reads_its_configured_intensity(sim):
    configured = AerodynamicsSimulator.SCENARIOS["turbulence_analysis"]["turbulence_intensity"]
    values = readings(sim, "turbulence_analysis")
    assert statistics.mean(values) == pytest.approx(configured, abs=0.01)
    assert min(values) > 0.05


def test_the_airflow_register_reports_the_same_intensity(sim):
    airflow = sim.vm.peripherals["airflow"]
    sim.load_scenario("turbulence_analysis")
    registers = []
    for _ in range(500):
        sim.tick()
        registers.append(airflow.read_reg(0x0C))
        assert registers[-1] == int(airflow.turbulence_intensity * 10000)
    # The register holds intensity * 10000: about 1000 for 0.1.
    assert statistics.mean(registers) == pytest.approx(1000, abs=100)


def test_wind_tunnel_test_keeps_the_background_turbulence(sim):
    """Guard: scenarios without a configured intensity keep the sensor's own draw."""
    values = readings(sim, "wind_tunnel_test")
    assert statistics.mean(values) < 0.05
