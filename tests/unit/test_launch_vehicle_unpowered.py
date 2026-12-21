# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression test: unpowered launch vehicle readings (#253).

Acceleration was recomputed only while the engine had thrust and fuel, so
after abort_sequence cut the thrust acceleration_g kept its last powered
value, and when liftoff burned the tank empty thrust_kn stayed 7600 kN and
acceleration_g stayed at 14.49 g while velocity and altitude stopped changing.
"""

import random

from eosim.engine.native.simulators.launch_vehicle import LaunchVehicleSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _sim_after_liftoff(ticks):
    random.seed(1)
    sim = LaunchVehicleSimulator(FakeVM())
    sim.setup()
    sim.load_scenario("liftoff")
    for _ in range(ticks):
        sim.tick()
    return sim


def test_abort_reports_no_acceleration():
    sim = _sim_after_liftoff(500)
    assert sim.state["acceleration_g"] != 0
    sim.load_scenario("abort_sequence")
    for _ in range(100):
        sim.tick()
        assert sim.state["thrust_kn"] == 0
        assert sim.state["acceleration_g"] == 0


def test_empty_tank_reports_no_thrust_and_no_acceleration():
    sim = _sim_after_liftoff(2002)
    assert sim.state["fuel_pct"] == 0
    for _ in range(500):
        sim.tick()
        assert sim.state["thrust_kn"] == 0
        assert sim.state["acceleration_g"] == 0


def test_stage_separation_refuels_and_thrusts_again():
    """Guard: a new stage after the tank runs dry is powered again."""
    sim = _sim_after_liftoff(2010)
    sim.load_scenario("stage_separation")
    sim.tick()
    assert sim.state["thrust_kn"] == 1000
    assert sim.state["acceleration_g"] != 0
