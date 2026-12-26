# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""The drone's pitch_deg follows the motors' front/back split (#242)."""

import random

import pytest

from eosim.engine.native.simulators.drone import DroneSimulator

# Each attitude estimate carries gauss(0, 0.3) noise and is rounded to 0.1 degree.
NOISE_DEG = 1.5


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


@pytest.fixture
def sim():
    random.seed(1)
    s = DroneSimulator(FakeVM())
    s.setup()
    return s


def front_back_split(sim):
    t = sim.vm.peripherals["esc0"].throttle
    return (t[0] + t[1] - t[2] - t[3]) / 4


def left_right_split(sim):
    t = sim.vm.peripherals["esc0"].throttle
    return (t[0] - t[1]) / 2


def test_waypoint_pitch_command_reads_as_pitch(sim):
    sim.load_scenario("waypoint_mission")
    for _ in range(50):
        sim.tick()
    t = sim.vm.peripherals["esc0"].throttle
    # The control: the mission commands full forward pitch and no roll.
    assert t[0] == t[1] and t[2] == t[3] and t[0] - t[2] == pytest.approx(40)
    assert sim.state["pitch_deg"] == pytest.approx(20, abs=NOISE_DEG)
    assert sim.state["roll_deg"] == pytest.approx(0, abs=NOISE_DEG)


def test_pitch_follows_the_front_back_split_every_tick(sim):
    sim.load_scenario("takeoff")
    for _ in range(100):
        sim.tick()
    # hover runs the roll and pitch loops, so both splits are non-zero here.
    sim.load_scenario("hover")
    for _ in range(300):
        sim.tick()
        assert sim.state["pitch_deg"] == pytest.approx(front_back_split(sim), abs=NOISE_DEG)


def test_roll_follows_the_left_right_split_every_tick(sim):
    """Guard: the roll estimate was already taken from the mixer's roll split."""
    sim.load_scenario("takeoff")
    for _ in range(100):
        sim.tick()
    sim.load_scenario("hover")
    for _ in range(300):
        sim.tick()
        assert sim.state["roll_deg"] == pytest.approx(left_right_split(sim), abs=NOISE_DEG)
