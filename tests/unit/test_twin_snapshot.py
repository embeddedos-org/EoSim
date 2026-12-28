# SPDX-License-Identifier: MIT
"""A digital twin's history is a record: later ticks must not change it."""

import copy
import random

import pytest

from eosim.digital_twin.twin import DigitalTwin
from eosim.engine.native.simulators import SimulatorFactory


class _VM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


@pytest.mark.parametrize("product, key", [("vehicle", "wheel_rpm"), ("cubesat", "attitude")])
def test_recorded_state_does_not_follow_the_simulator(product, key):
    random.seed(1)
    sim = SimulatorFactory.create(product, _VM())
    twin = DigitalTwin("t", sim)
    recorded = twin.sync()
    expected = copy.deepcopy(recorded)
    for _ in range(60):
        sim.tick()
    latest = twin.sync()

    assert twin.history[0] == expected
    assert latest[key] is not recorded[key]
    assert latest[key] != recorded[key], "the simulator should have moved on"
