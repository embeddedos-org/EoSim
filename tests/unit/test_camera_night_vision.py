# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""The home camera night_vision scenario keeps night mode and IR on (#236)."""

import random

import pytest

from eosim.engine.native.simulators.camera import HomeCameraSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


@pytest.fixture
def sim():
    random.seed(1)
    s = HomeCameraSimulator(FakeVM())
    s.setup()
    return s


def test_night_vision_holds_night_mode_and_ir_on_every_tick(sim):
    sim.load_scenario("night_vision")
    for tick in range(1000):
        sim.tick()
        assert sim.state["night_mode"] is True, tick
        assert sim.state["ir_active"] is True, tick


def test_the_light_sensor_reads_dark_in_night_vision(sim):
    sim.load_scenario("night_vision")
    light = sim.vm.peripherals["light0"]
    for _ in range(200):
        sim.tick()
        assert light.lux < 10
        assert light.read_reg(0x00) < 1000


def test_daylight_scenarios_leave_night_mode_off(sim):
    """Guard: with the sensor's daylight reading, night mode stays off."""
    sim.load_scenario("pan_tilt")
    for _ in range(100):
        sim.tick()
    assert sim.state["night_mode"] is False
    assert sim.state["ir_active"] is False
