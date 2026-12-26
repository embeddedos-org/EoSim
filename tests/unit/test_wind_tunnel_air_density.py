# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""WindTunnelSensor air density falls as temperature rises (#275)."""

import random

import pytest

from eosim.engine.native.peripherals.sensors_aerodynamics import WindTunnelSensor


def dynamic_pressure(temperature_k):
    random.seed(0)
    tunnel = WindTunnelSensor()
    tunnel.temperature_k = temperature_k
    tunnel.set_airspeed(50.0)
    tunnel.simulate_tick()
    return tunnel.airspeed_mps, tunnel.dynamic_pressure_pa


@pytest.mark.parametrize("temperature_k", [250.0, 350.0])
def test_dynamic_pressure_uses_ideal_gas_density(temperature_k):
    v, q = dynamic_pressure(temperature_k)
    rho = 1.225 * 288.15 / temperature_k
    assert q == pytest.approx(0.5 * rho * v * v, rel=1e-9)


def test_a_hot_tunnel_reads_less_dynamic_pressure_than_a_cold_one():
    _, q_cold = dynamic_pressure(250.0)
    _, q_hot = dynamic_pressure(350.0)
    assert q_hot < q_cold


def test_sea_level_standard_is_unchanged():
    """Guard: at 288.15 K both formulas give 1.225 kg/m^3."""
    v, q = dynamic_pressure(288.15)
    assert q == pytest.approx(0.5 * 1.225 * v * v, rel=1e-9)
