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


def test_the_tick_the_alarm_comes_on_in_moves_no_ore_and_drills_nothing(sim):
    run(sim, "conveyor_run", 50)
    run(sim, "drilling_operation", 50)
    ore_before = sim.state["ore_tons"]
    depth_before = sim.state["drill_depth_m"]
    # Drilling is the active scenario and the conveyor is still running.
    # 40 ppm is 30 noise sigmas above the threshold: this tick alarms.
    sim.state["gas_level_ppm"] = 40.0
    sim.tick()
    assert sim.state["alarm_active"] is True
    assert sim.state["gas_trip"] is True
    assert sim.state["ore_tons"] == ore_before
    assert sim.state["drill_depth_m"] == depth_before


def test_the_threshold_is_25_ppm_and_the_level_has_to_pass_it(sim, monkeypatch):
    monkeypatch.setattr(random, "gauss", lambda mu, sigma: mu)
    monkeypatch.setattr(MiningSimulator, "GAS_SETTLE_PER_TICK", 0.0)
    assert MiningSimulator.GAS_ALARM_PPM == 25
    sim.state["gas_level_ppm"] = 25.0
    sim.tick()
    assert sim.state["alarm_active"] is False
    assert sim.state["gas_trip"] is False
    sim.state["gas_level_ppm"] = 25.5
    sim.tick()
    assert sim.state["alarm_active"] is True
    assert sim.state["gas_trip"] is True


@pytest.mark.parametrize("seed", range(20))
def test_background_gas_alone_does_not_trip_a_long_run(seed):
    # The level used to be an unbounded random walk: about a quarter of
    # seeds passed 25 ppm within 1000 ticks with no gas event.
    random.seed(seed)
    s = MiningSimulator(FakeVM())
    s.setup()
    s.load_scenario("conveyor_run")
    peak = 0.0
    for _ in range(5000):
        s.tick()
        peak = max(peak, s.state["gas_level_ppm"])
    assert s.state["gas_trip"] is False
    assert peak < 20


def test_the_level_settles_back_after_a_gas_event(sim):
    run(sim, "gas_detection", 20)
    run(sim, "ventilation_control", 300)
    assert sim.state["gas_level_ppm"] < 15
    assert sim.state["alarm_active"] is False
    assert sim.state["gas_trip"] is True


def test_gas_detection_still_drives_the_level_while_tripped(sim):
    trip(sim)
    run(sim, "ventilation_control", 300)
    assert sim.state["gas_level_ppm"] < 15
    run(sim, "gas_detection", 5)
    assert sim.state["gas_level_ppm"] > 15


def test_a_machine_restarted_behind_the_trip_is_stopped_on_the_next_tick(sim):
    trip(sim)
    run(sim, "ventilation_control", 300)
    ore = sim.state["ore_tons"]
    # A caller that writes the state directly, with the gas long cleared.
    sim.state["conveyor_speed_mps"] = 2.5
    sim.state["gas_trip"] = False
    sim.tick()
    assert sim.state["conveyor_speed_mps"] == 0
    assert sim.state["gas_trip"] is True
    assert sim.state["ore_tons"] == ore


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
