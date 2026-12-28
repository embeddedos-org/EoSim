# SPDX-License-Identifier: MIT
"""Locking the screen of the iOS device locks Face ID."""

import random

from eosim.engine.native.simulators import SimulatorFactory


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _sim(seed=0):
    random.seed(seed)
    return SimulatorFactory.create("iphone", FakeVM())


def _run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()
    return sim.state


def test_screen_lock_locks_face_id():
    sim = _sim()
    assert _run(sim, 20, "face_id_unlock")["face_id_locked"] is False
    state = _run(sim, 10, "power_management")
    assert state["screen_on"] is False
    assert state["face_id_locked"] is True


def test_waking_the_screen_does_not_unlock():
    sim = _sim()
    _run(sim, 20, "face_id_unlock")
    state = _run(sim, 60, "power_management")
    assert state["screen_on"] is True
    assert state["face_id_locked"] is True


def test_face_id_unlocks_again_after_a_lock():
    sim = _sim()
    _run(sim, 20, "face_id_unlock")
    _run(sim, 60, "power_management")
    assert _run(sim, 5, "face_id_unlock")["face_id_locked"] is True
    assert _run(sim, 15)["face_id_locked"] is False
