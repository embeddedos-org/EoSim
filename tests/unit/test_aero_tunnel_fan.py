# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""The wind tunnel fan runs at the speed every aerodynamics scenario sets (#230)."""

import random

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


def run(sim, scenario, ticks):
    sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()


@pytest.mark.parametrize(
    "scenario, airspeed",
    [("drag_reduction", 60), ("turbulence_analysis", 40), ("airfoil_sweep", 30)],
)
def test_the_fan_follows_the_scenario_airspeed(sim, scenario, airspeed):
    run(sim, scenario, 200)
    fan = sim.vm.peripherals["fan"]
    # The fan maps 100 rpm to 1 m/s, as wind_tunnel_test already does.
    assert fan.target_speed_rpm == airspeed * 100
    assert fan.flow_velocity_mps == pytest.approx(airspeed, rel=0.02)
    assert fan.read_reg(0x00) == fan.fan_speed_rpm > 0


def test_mach_transition_drives_the_fan_with_the_sweep(sim):
    fan = sim.vm.peripherals["fan"]
    tunnel = sim.vm.peripherals["wind_tunnel"]
    sim.load_scenario("mach_transition")
    for _ in range(800):
        sim.tick()
        assert fan.target_speed_rpm == int(tunnel.airspeed_mps * 100)
    # The sweep ends at Mach 1.3 at 340 m/s per Mach: 442 m/s.
    assert fan.target_speed_rpm == int(1.3 * 340 * 100)
    assert fan.flow_velocity_mps == pytest.approx(442, rel=0.02)


def test_wind_tunnel_test_keeps_its_fan_speed(sim):
    """Guard: the scenario that already drove the fan is unchanged."""
    run(sim, "wind_tunnel_test", 200)
    assert sim.vm.peripherals["fan"].target_speed_rpm == 5000
