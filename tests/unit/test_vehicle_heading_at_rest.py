# SPDX-License-Identifier: MIT
"""Regression tests: the GPS heading turns only while the vehicle moves."""

import random

from eosim.engine.native.simulators.vehicle import VehicleSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def make(seed=1):
    random.seed(seed)
    sim = VehicleSimulator(FakeVM())
    sim.setup()
    return sim


def run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()


def test_heading_is_steady_while_the_wheel_turns_at_rest():
    sim = make()
    gps = sim.vm.peripherals["gps0"]
    heading = gps.heading_deg
    sim.vm.peripherals["steering"].write_reg(0x00, 3000)
    run(sim, 100)
    assert sim.state["speed_kmh"] == 0
    assert sim.state["steering_deg"] == 30
    assert gps.heading_deg == heading


def test_heading_still_turns_while_moving():
    sim = make()
    gps = sim.vm.peripherals["gps0"]
    heading = gps.heading_deg
    sim.vm.peripherals["steering"].write_reg(0x00, 3000)
    sim.vm.peripherals["throttle"].write_reg(0x00, 2000)
    run(sim, 20)
    assert sim.state["speed_kmh"] > 0
    assert gps.heading_deg != heading
