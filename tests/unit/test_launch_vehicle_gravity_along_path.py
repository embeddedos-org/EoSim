# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression test: only gravity's along-path component opposes thrust (#254).

The powered-flight acceleration subtracted the whole of g whatever the
trajectory angle, so orbit_insertion's horizontal 500 kN burn (angle 0, no
altitude change) slowed the rocket from 2323 to 2094 m/s.
"""

import random

from eosim.engine.native.simulators.launch_vehicle import LaunchVehicleSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _sim():
    random.seed(1)
    sim = LaunchVehicleSimulator(FakeVM())
    sim.setup()
    return sim


def test_horizontal_burn_speeds_the_rocket_up():
    sim = _sim()
    sim.load_scenario("liftoff")
    for _ in range(1500):
        sim.tick()
    start_velocity = sim.state["velocity_mps"]
    start_altitude = sim.state["altitude_km"]
    sim.load_scenario("orbit_insertion")
    sim.tick()
    assert sim.state["acceleration_g"] > 0
    for _ in range(100):
        sim.tick()
    assert sim.state["velocity_mps"] > start_velocity
    assert sim.state["altitude_km"] == start_altitude


def test_vertical_ascent_still_loses_full_gravity():
    """Guard: at 90 degrees the whole of g opposes thrust, as before."""
    sim = _sim()
    sim.load_scenario("liftoff")
    sim.tick()
    # First liftoff tick: angle 90, full tank -> 7600 kN / 500 t - 9.81 m/s^2.
    assert sim.state["trajectory_angle_deg"] == 90
    expected_g = round((7600 * 1000 / 500000 - 9.81) / 9.81, 2)
    assert sim.state["acceleration_g"] == expected_g
