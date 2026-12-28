# SPDX-License-Identifier: MIT
"""Regression tests: a drone disarmed in the air falls to the ground."""

import random

from eosim.engine.native.simulators.drone import DroneSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def make(seed=1):
    random.seed(seed)
    sim = DroneSimulator(FakeVM())
    sim.setup()
    return sim


def run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()


def test_drone_disarmed_in_the_air_falls():
    sim = make()
    sim.set_flight_mode("ALT_HOLD")
    sim.state["altitude_m"] = 10
    sim.set_flight_mode("DISARMED")
    altitudes = []
    for _ in range(200):
        sim.tick()
        altitudes.append(sim.state["altitude_m"])
    assert altitudes[0] < 10
    assert altitudes == sorted(altitudes, reverse=True)
    assert altitudes[-1] == 0
    assert sim.state["vz_mps"] == 0
    assert sim.state["motor_rpm"] == [0, 0, 0, 0]


def test_barometer_follows_the_fall():
    sim = make()
    sim.set_flight_mode("ALT_HOLD")
    sim.state["altitude_m"] = 10
    baro = sim.vm.peripherals["baro0"]
    run(sim, 1)
    in_the_air = baro.pressure_kpa
    sim.set_flight_mode("DISARMED")
    run(sim, 200)
    assert baro.pressure_kpa > in_the_air + 0.05


def test_disarmed_drone_on_the_ground_stays_there():
    sim = make()
    run(sim, 100)
    assert sim.state["flight_mode"] == "DISARMED"
    assert sim.state["altitude_m"] == 0
    assert sim.state["vz_mps"] == 0
