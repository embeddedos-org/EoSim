# SPDX-License-Identifier: MIT
"""The mining simulator's gas alarm stops the drill and the conveyor (#151)."""

import random

import pytest

from eosim.engine.native.simulators.mining import MiningSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


@pytest.fixture
def sim():
    random.seed(1)
    s = MiningSimulator(FakeVM())
    s.setup()
    return s


def run(sim, scenario, ticks):
    sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()


def start_machines(sim):
    run(sim, "drilling_operation", 50)
    run(sim, "conveyor_run", 50)
    # The control: both were running, with no alarm, before the gas came.
    assert sim.state["drill_rpm"] == 120
    assert sim.state["conveyor_speed_mps"] == 2.5
    assert sim.state["alarm_active"] is False
    assert sim.state["gas_trip"] is False


def trip(sim):
    start_machines(sim)
    sim.load_scenario("gas_detection")
    for _ in range(50):
        sim.tick()
        if sim.state["gas_trip"]:
            break
    assert sim.state["gas_trip"] is True


def test_the_issue_sequence_stops_the_drill_and_the_conveyor(sim):
    start_machines(sim)
    sim.load_scenario("gas_detection")
    ore_at_trip = None
    for _ in range(50):
        sim.tick()
        if sim.state["alarm_active"]:
            # Every tick with the alarm on, from the first.
            assert sim.state["gas_trip"] is True
            assert sim.state["drill_rpm"] == 0
            assert sim.state["conveyor_speed_mps"] == 0
        if sim.state["gas_trip"] and ore_at_trip is None:
            ore_at_trip = sim.state["ore_tons"]
    assert ore_at_trip is not None
    assert sim.state["ore_tons"] == ore_at_trip


def test_the_tick_the_alarm_comes_on_in_moves_no_ore(sim):
    start_machines(sim)
    ore_before = sim.state["ore_tons"]
    sim.load_scenario("gas_detection")
    sim.state["gas_level_ppm"] = 5.0
    # gas_detection sets the level to about 30 (sigma 5) on its first tick;
    # with this seed that tick is above the threshold.
    sim.tick()
    assert sim.state["alarm_active"] is True
    assert sim.state["ore_tons"] == ore_before


def test_the_trip_holds_when_the_gas_clears(sim):
    trip(sim)
    sim.load_scenario("ventilation_control")
    sim.state["gas_level_ppm"] = 5.0
    for _ in range(20):
        sim.tick()
    # alarm_active follows the level; the trip does not.
    assert sim.state["alarm_active"] is False
    assert sim.state["gas_trip"] is True
    assert sim.state["drill_rpm"] == 0
    assert sim.state["conveyor_speed_mps"] == 0


@pytest.mark.parametrize("scenario", ["drilling_operation", "conveyor_run"])
def test_a_scenario_loaded_after_the_trip_starts_no_machine(sim, scenario):
    trip(sim)
    sim.state["gas_level_ppm"] = 5.0
    depth = sim.state["drill_depth_m"]
    ore = sim.state["ore_tons"]
    sim.load_scenario(scenario)
    for _ in range(30):
        sim.tick()
        assert sim.state["drill_rpm"] == 0
        assert sim.state["conveyor_speed_mps"] == 0
    assert sim.state["drill_depth_m"] == depth
    assert sim.state["ore_tons"] == ore
    # The scenario is recorded, so the state says what was asked for.
    assert sim.state["scenario"] == scenario


def test_no_blast_is_fired_while_tripped(sim):
    trip(sim)
    sim.load_scenario("ventilation_control")
    sim.state["gas_level_ppm"] = 5.0
    sim.tick()
    sim.load_scenario("blast_sequence")
    for _ in range(15):
        sim.tick()
    # The blast adds 20 ppm at its tenth step; noise is sigma 0.5 a tick.
    assert sim.state["gas_level_ppm"] < 15
    assert sim.state["gas_trip"] is True


def test_a_blast_trips_the_mine_when_its_gas_passes_the_threshold(sim):
    start_machines(sim)
    sim.state["gas_level_ppm"] = 10.0
    sim.load_scenario("blast_sequence")
    for _ in range(15):
        sim.tick()
    assert sim.state["gas_trip"] is True
    assert sim.state["conveyor_speed_mps"] == 0


def test_setup_does_not_clear_the_trip(sim):
    trip(sim)
    sim.setup()
    assert sim.state["gas_trip"] is True
    sim.load_scenario("drilling_operation")
    for _ in range(5):
        sim.tick()
        assert sim.state["drill_rpm"] == 0


def test_reset_then_setup_clears_the_trip(sim):
    trip(sim)
    sim.reset()
    sim.setup()
    assert sim.state["gas_trip"] is False
    run(sim, "drilling_operation", 5)
    assert sim.state["drill_rpm"] == 120


def test_ventilation_still_responds_while_tripped(sim):
    trip(sim)
    run(sim, "ventilation_control", 5)
    assert sim.state["ventilation_cfm"] > 6000


def test_without_gas_nothing_trips(sim):
    start_machines(sim)
    ore = sim.state["ore_tons"]
    run(sim, "conveyor_run", 50)
    assert sim.state["gas_trip"] is False
    assert sim.state["ore_tons"] > ore
