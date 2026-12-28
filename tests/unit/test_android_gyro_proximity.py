# SPDX-License-Identifier: MIT
"""The Android gyroscope and proximity readings follow their sensors."""

import random

from eosim.engine.native.simulators import SimulatorFactory


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _sim(seed=0):
    random.seed(seed)
    return SimulatorFactory.create("android_phone", FakeVM())


def _run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()
    return sim.state


def test_gyro_follows_the_imu():
    sim = _sim()
    sim.vm.peripherals["imu0"].set_gyro(10.0, -20.0, 30.0)
    state = _run(sim, 1)
    gyro = sim.vm.peripherals["imu0"].gyro
    assert [state["gyro_x"], state["gyro_y"], state["gyro_z"]] == [round(g, 3) for g in gyro]
    assert state["gyro_z"] > 25


def test_proximity_follows_the_sensor():
    sim = _sim()
    sim.vm.peripherals["prox0"].set_value(2.5)
    state = _run(sim, 1)
    assert state["proximity_cm"] == round(sim.vm.peripherals["prox0"].distance_cm, 1)
    assert state["proximity_cm"] < 5


def test_sensor_polling_sees_the_gyro_move():
    sim = _sim()
    sim.load_scenario("sensor_polling")
    assert len({_run(sim, 1)["gyro_x"] for _ in range(50)}) > 10
