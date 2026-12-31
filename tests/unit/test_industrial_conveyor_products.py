# SPDX-License-Identifier: MIT
"""conveyor_sorting carries products past the sensor."""

import random

from eosim.engine.native.simulators import SimulatorFactory


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _sim(seed=0):
    random.seed(seed)
    return SimulatorFactory.create("industrial_plc", FakeVM())


def _run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()
    return sim.state


def test_products_pass_the_sensor():
    assert _run(_sim(), 200, "conveyor_sorting")["product_count"] == 10


def test_the_sorting_relay_pulses():
    sim = _sim()
    sim.load_scenario("conveyor_sorting")
    relay = [_run(sim, 1)["relay_states"][0] for _ in range(100)]
    assert relay.count(True) == 5
    assert relay[-1] is False


def test_nothing_is_left_at_the_sensor_after_the_scenario():
    sim = _sim()
    _run(sim, 11, "conveyor_sorting")  # stops on the tick with a product at the sensor
    count = sim.state["product_count"]
    state = _run(sim, 50, "batch_mixing")
    assert state["product_count"] == count
    assert state["relay_states"][0] is False


def test_a_stopped_line_carries_nothing():
    sim = _sim()
    sim.load_scenario("emergency_stop")
    assert _run(sim, 200, "conveyor_sorting")["product_count"] == 0


def test_other_scenarios_carry_nothing():
    assert _run(_sim(), 200, "cnc_positioning")["product_count"] == 0
