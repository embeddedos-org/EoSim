# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Wind tunnel airspeed stays at its set point instead of random-walking away (#231)."""

import random

import pytest

from eosim.engine.native.peripherals.sensors_aerodynamics import WindTunnelSensor
from eosim.engine.native.simulators.aerodynamics import AerodynamicsSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


@pytest.mark.parametrize("seed", range(10))
def test_wind_tunnel_test_holds_50_mps_over_a_long_run(seed):
    random.seed(seed)
    sim = AerodynamicsSimulator(FakeVM())
    sim.setup()
    sim.load_scenario("wind_tunnel_test")
    for _ in range(20000):
        sim.tick()
    # The sensor noise is gauss(0, 0.05); five sigma is 0.25 m/s.
    assert sim.state["airspeed_mps"] == pytest.approx(50, abs=0.25)


def test_the_sensor_reads_around_its_set_point_every_tick():
    random.seed(3)
    tunnel = WindTunnelSensor()
    tunnel.set_airspeed(80)
    readings = []
    for _ in range(5000):
        tunnel.simulate_tick()
        readings.append(tunnel.airspeed_mps)
    assert max(abs(r - 80) for r in readings) < 0.3
    assert tunnel.read_reg(0x00) == pytest.approx(80000, abs=300)


def test_a_new_set_point_replaces_the_old_one():
    """Guard: set_airspeed still moves the tunnel at once (unchanged behaviour)."""
    random.seed(4)
    tunnel = WindTunnelSensor()
    tunnel.set_airspeed(30)
    tunnel.simulate_tick()
    tunnel.set_airspeed(120)
    assert tunnel.airspeed_mps == 120
    tunnel.simulate_tick()
    assert tunnel.airspeed_mps == pytest.approx(120, abs=0.3)
