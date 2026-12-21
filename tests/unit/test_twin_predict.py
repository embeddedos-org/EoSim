# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests for #292: DigitalTwin.predict must not advance the mirrored simulator."""

import random

from eosim.digital_twin.twin import DigitalTwin
from eosim.engine.native.simulators import SimulatorFactory


class _TickSim:
    def __init__(self):
        self.tick_count = 0

    def tick(self):
        self.tick_count += 1

    def get_state(self):
        return {"tick": self.tick_count}


class _VM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def test_predict_leaves_the_mirror_where_it_was():
    sim = _TickSim()
    twin = DigitalTwin("t", sim)
    assert twin.sync()["tick"] == 0

    states = twin.predict(steps=10)

    assert [s["tick"] for s in states] == list(range(1, 11))
    assert sim.tick_count == 0
    assert twin.sync()["tick"] == 0


def test_repeated_predictions_start_from_the_same_state():
    twin = DigitalTwin("t", _TickSim())
    assert twin.predict(steps=3) == twin.predict(steps=3)


def test_predict_on_a_real_simulator_keeps_its_state():
    random.seed(292)
    sim = SimulatorFactory.create("automotive_ecu", _VM())
    sim.setup()
    for _ in range(5):
        sim.tick()
    twin = DigitalTwin("ecu", sim)
    before = sim.get_state()

    predictions = twin.predict(steps=20)

    assert len(predictions) == 20
    assert sim.tick_count == 5
    assert sim.get_state() == before
