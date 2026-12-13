# SPDX-License-Identifier: MIT
"""The oil & gas simulator's emergency shutdown holds until reset() (#152)."""

import random

import pytest

from eosim.engine.native.simulators.oil_gas import OilGasSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


@pytest.fixture
def sim():
    random.seed(1)
    s = OilGasSimulator(FakeVM())
    s.setup()
    return s


def run(sim, scenario, ticks):
    sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()


def shut_down(sim):
    run(sim, "compressor_station", 20)
    assert sim.state["compressor_rpm"] == 3600  # the control: it was running
    run(sim, "emergency_shutdown", 20)
    assert sim.state["esd_active"] is True
    assert sim.state["valve_position_pct"] == 0
    assert sim.state["compressor_rpm"] == 0


def test_a_scenario_loaded_after_the_shutdown_does_not_restart_the_compressor(sim):
    shut_down(sim)
    pressure_before = sim.state["pressure_psi"]
    sim.load_scenario("compressor_station")
    for _ in range(50):
        sim.tick()
        assert sim.state["compressor_rpm"] == 0
    assert sim.state["esd_active"] is True
    # The scenario raised the pressure by 10 per tick: 500 over this run.
    # What is left is the simulator's own noise (sigma 5 per tick).
    assert abs(sim.state["pressure_psi"] - pressure_before) < 250


def test_a_scenario_loaded_after_the_shutdown_does_not_open_the_valve(sim):
    shut_down(sim)
    sim.load_scenario("pipeline_flow")
    for _ in range(5):
        sim.tick()
        assert sim.state["valve_position_pct"] == 0
    assert sim.state["esd_active"] is True
    # The scenario is recorded, so the state says what was asked for.
    assert sim.state["scenario"] == "pipeline_flow"


def test_the_shutdown_holds_through_every_other_scenario(sim):
    shut_down(sim)
    integrity = sim.state["pipeline_integrity"]
    for name in ("wellhead_control", "pig_run", "pipeline_flow", "compressor_station"):
        run(sim, name, 10)
        assert sim.state["valve_position_pct"] == 0
        assert sim.state["compressor_rpm"] == 0
        assert sim.state["pressure_psi"] < 2000  # wellhead_control sets about 2500
    assert sim.state["pipeline_integrity"] == integrity  # no pig moves in a shut line


def test_the_shutdown_latches_when_it_is_loaded_not_a_tick_later(sim):
    run(sim, "compressor_station", 5)
    sim.load_scenario("emergency_shutdown")
    sim.load_scenario("compressor_station")  # no tick in between
    for _ in range(5):
        sim.tick()
    assert sim.state["esd_active"] is True
    assert sim.state["compressor_rpm"] == 0
    assert sim.state["valve_position_pct"] == 0


def test_reset_and_setup_clear_the_shutdown(sim):
    shut_down(sim)
    sim.reset()
    sim.setup()
    assert sim.state["esd_active"] is False
    run(sim, "compressor_station", 5)
    assert sim.state["compressor_rpm"] == 3600


def test_scenarios_still_run_when_no_shutdown_is_active(sim):
    run(sim, "pipeline_flow", 5)
    assert sim.state["esd_active"] is False
    assert sim.state["valve_position_pct"] == 80
    run(sim, "wellhead_control", 5)
    assert sim.state["pressure_psi"] > 2000


def test_the_shutdown_takes_effect_when_setup_follows_the_load():
    random.seed(1)
    s = OilGasSimulator(FakeVM())
    s.setup()
    s.load_scenario("emergency_shutdown")
    s.setup()  # a fresh state: esd_active is False again
    for _ in range(3):
        s.tick()
    assert s.state["esd_active"] is True
    assert s.state["valve_position_pct"] == 0
