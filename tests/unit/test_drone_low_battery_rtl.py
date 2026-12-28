# SPDX-License-Identifier: MIT
"""Regression tests for the drone low_battery_rtl scenario (#463)."""

import random

import pytest

from eosim.engine.native.simulators.drone import DroneSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _make_drone(seed=1):
    random.seed(seed)
    sim = DroneSimulator(FakeVM())
    sim.setup()
    return sim


@pytest.mark.parametrize("seed", range(4))
def test_low_battery_rtl_mid_flight_waits_for_trigger_then_enters_rtl(seed):
    sim = _make_drone(seed)
    sim.load_scenario("takeoff")
    for _ in range(3000):
        sim.tick()

    sim.load_scenario("low_battery_rtl")
    bms = sim.vm.peripherals["bms0"]
    trigger = DroneSimulator.SCENARIOS["low_battery_rtl"]["soc_trigger"]
    assert bms.soc_percent > trigger
    assert bms.cell_voltages == [bms.voltage_mv // bms.cell_count] * bms.cell_count
    assert sim.state["flight_mode"] == "ALT_HOLD"

    rtl_tick = None
    for step in range(1, 500):
        sim.tick()
        if bms.soc_percent >= trigger:
            assert sim.state["flight_mode"] == "ALT_HOLD"
        elif rtl_tick is None:
            rtl_tick = step
            assert sim.state["flight_mode"] == "RTL"
            break

    assert rtl_tick is not None and rtl_tick > 1


@pytest.mark.parametrize("seed", range(4))
def test_low_battery_rtl_on_fresh_simulator_arms_and_triggers_rtl(seed):
    sim = _make_drone(seed)
    bms = sim.vm.peripherals["bms0"]
    bms.charging = True

    sim.load_scenario("low_battery_rtl")
    trigger = DroneSimulator.SCENARIOS["low_battery_rtl"]["soc_trigger"]
    assert bms.charging is False
    assert sim.state["flight_mode"] == "ALT_HOLD"
    assert sim.vm.peripherals["esc0"].armed is True
    assert sim.vm.peripherals["esc0"].enabled is True

    rtl_tick = None
    for step in range(1, 500):
        sim.tick()
        if bms.soc_percent >= trigger:
            assert sim.state["flight_mode"] == "ALT_HOLD"
        elif rtl_tick is None:
            rtl_tick = step
            assert sim.state["flight_mode"] == "RTL"
            break

    assert rtl_tick is not None and rtl_tick > 1


def test_low_battery_rtl_preserves_already_lower_soc():
    sim = _make_drone(1)
    sim.load_scenario("hover")
    sim.vm.peripherals["bms0"].soc_percent = 15.0

    sim.load_scenario("low_battery_rtl")
    assert sim.vm.peripherals["bms0"].soc_percent == 15.0

    sim.tick()
    assert sim.state["flight_mode"] == "RTL"
