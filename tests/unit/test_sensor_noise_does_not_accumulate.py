# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Sensor noise stays on the reading and is not summed into it."""

import importlib
import math
import random

import pytest

PKG = "eosim.engine.native.peripherals.sensors_"

# module, class, attribute, value to hold, noise sigma per reading
READINGS = [
    ("aerodynamics", "PitotTube", "total_pressure_pa", 101325.0, 1.0),
    ("aerodynamics", "PitotTube", "static_pressure_pa", 101325.0, 0.5),
    ("aerodynamics", "ForceBalance", "lift_n", 250.0, 0.1),
    ("aerodynamics", "ForceBalance", "drag_n", 20.0, 0.05),
    ("environment", "HumiditySensor", "humidity_pct", 50.0, 0.1),
    ("environment", "SoilMoistureSensor", "moisture_pct", 40.0, 0.05),
    ("environment", "PHSensor", "ph_value", 7.0, 0.01),
    ("environment", "GasSensor", "concentration_ppm", 400.0, 1),
    ("environment", "WaterLevelSensor", "level_cm", 100.0, 0.1),
    ("environment", "UVSensor", "uv_index", 3.0, 0.1),
    ("environment", "NoiseLevelSensor", "level_db", 40.0, 0.5),
    ("industrial", "LoadCell", "force_kg", 500.0, 0.1),
    ("industrial", "FlowSensor", "flow_lpm", 12.0, 0.05),
    ("industrial", "VibrationSensor", "rms_g", 1.0, 0.01),
    ("industrial", "TorqueSensor", "torque_nm", -30.0, 0.1),
    ("industrial", "StrainGauge", "strain_ue", 0.0, 0.5),
    ("industrial", "LevelSensor", "level_m", 5.0, 0.01),
    ("imaging", "ThermalCamera", "center_temp_c", 28.0, 0.1),
    ("imaging", "InfraredSensor", "object_temp_c", 25.0, 0.05),
    ("imaging", "InfraredSensor", "ambient_temp_c", 22.0, 0.02),
]


def _sensor(module, cls):
    return getattr(importlib.import_module(PKG + module), cls)()


@pytest.mark.parametrize("module, cls, attr, value, sigma", READINGS)
def test_reading_stays_at_the_value_set(module, cls, attr, value, sigma):
    random.seed(11)
    sensor = _sensor(module, cls)
    for held in (value, value * 0.9 + 0.5):  # the second is assigned mid-run
        setattr(sensor, attr, held)
        readings = []
        for _ in range(5000):
            sensor.simulate_tick()
            readings.append(getattr(sensor, attr))
        assert max(abs(r - held) for r in readings) < 10 * sigma
        assert len(set(readings)) > 100  # still noisy


def test_pitot_tube_at_rest_shows_only_noise():
    random.seed(11)
    pitot = _sensor("aerodynamics", "PitotTube")
    pitot.set_pressures(101325.0, 101325.0)
    for _ in range(20000):
        pitot.simulate_tick()
        assert pitot.indicated_airspeed_mps < 4  # sqrt(2 * 10 Pa / 1.225)


def test_airflow_velocity_holds_its_set_vector():
    random.seed(11)
    flow = _sensor("aerodynamics", "AirflowSensor")
    flow.set_velocity(40.0, 0.0, -2.0)
    for _ in range(20000):
        flow.simulate_tick()
    assert flow.velocity == pytest.approx([40.0, 0.0, -2.0], abs=0.2)
    assert flow.reynolds_number == pytest.approx(math.hypot(40, 2) / 1.46e-5, rel=0.01)
    flow.velocity[0] = 10.0
    flow.simulate_tick()
    assert flow.velocity[0] == pytest.approx(10.0, abs=0.2)


def test_co_sensor_in_clean_air_stays_near_zero():
    from eosim.engine.native.peripherals.sensors_environment import GasSensor

    random.seed(11)
    co = GasSensor(gas_type="CO")
    for _ in range(20000):
        co.simulate_tick()
        assert 0 <= co.concentration_ppm < 10


def test_limits_hold_and_are_left_again():
    random.seed(11)
    cell = _sensor("industrial", "LoadCell")
    cell.force_kg = 5000.0
    cell.simulate_tick()
    assert cell.force_kg == cell.max_kg
    cell.force_kg = 10.0
    cell.simulate_tick()
    assert cell.force_kg == pytest.approx(10.0, abs=1.0)
