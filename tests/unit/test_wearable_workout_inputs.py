# SPDX-License-Identifier: MIT
"""The movement and pulse of a workout end with it."""

import random

import pytest

from eosim.engine.native.simulators import SimulatorFactory


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _sim(seed=0):
    random.seed(seed)
    return SimulatorFactory.create("wearable_device", FakeVM())


def _run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()
    return sim.state


@pytest.mark.parametrize("ticks", [10, 107, 300])
@pytest.mark.parametrize("scenario", ["workout_detection", "step_counting"])
def test_no_steps_while_asleep(scenario, ticks):
    sim = _sim()
    _run(sim, ticks, scenario)
    steps = sim.state["steps"]
    assert _run(sim, 500, "sleep_tracking")["steps"] - steps <= 1


def test_the_pulse_returns_to_rest():
    sim = _sim()
    assert _run(sim, 900, "workout_detection")["heart_rate"] > 150
    assert _run(sim, 5, "heart_rate_monitor")["heart_rate"] == pytest.approx(72, abs=5)


def test_a_workout_still_counts_steps():
    assert _run(_sim(), 300, "workout_detection")["steps"] > 10


def test_values_set_by_the_caller_are_kept():
    sim = _sim()
    sim.vm.peripherals["spo2_0"].set_value(95, 130)
    assert _run(sim, 5, "heart_rate_monitor")["heart_rate"] == pytest.approx(130, abs=5)
