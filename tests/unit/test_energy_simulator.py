# SPDX-License-Identifier: MIT
"""Battery direction in the energy simulator's charge_discharge scenario."""

import random

import pytest

from eosim.engine.native.simulators.energy import EnergySimulator

# The scenario's cycle is 400 steps: it charges on steps 0..199 and
# discharges on steps 200..399.
CHARGE_HALF_STEPS = 200


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


@pytest.fixture
def sim():
    random.seed(1)
    s = EnergySimulator(FakeVM())
    s.setup()
    return s


def test_charge_half_of_the_cycle_charges_at_night(sim):
    # tick_count 0..99 is simulated midnight to 1 am: no solar, so the
    # load alone would discharge the battery. The scenario's first 200
    # steps are the charge half of its cycle.
    sim.load_scenario("charge_discharge")
    bms = sim.vm.peripherals["bms0"]
    soc_start = bms.soc_percent
    for _ in range(50):
        sim.tick()
    assert bms.charging is True
    assert bms.soc_percent > soc_start


def test_discharge_half_of_the_cycle_discharges_at_noon(sim):
    # Around simulated noon the panel covers the load, so the surplus
    # alone would charge the battery. Steps 200..399 are the discharge
    # half of the cycle.
    sim.load_scenario("charge_discharge")
    bms = sim.vm.peripherals["bms0"]

    # Reach the discharge half by ticking, not by assigning the private
    # step counter, so the test drives the simulator the way a caller does.
    for _ in range(CHARGE_HALF_STEPS):
        sim.tick()
    assert bms.charging is True, "precondition: the charge half runs first"

    # Move the clock to simulated noon, where the solar surplus alone would
    # charge the battery. The scenario's cycle must still win.
    sim.tick_count = 1000
    for _ in range(50):
        sim.tick()
    assert bms.charging is False


def test_without_the_scenario_the_solar_surplus_decides(sim):
    bms = sim.vm.peripherals["bms0"]
    for _ in range(10):
        sim.tick()
    assert bms.charging is False  # night: load > solar
    sim.tick_count = 1100
    for _ in range(10):
        sim.tick()
    assert bms.charging is True  # noon: solar > load


# Island mode (#171): the grid is an input, and mode / island_mode follow it.
# The grid_sync test is the one that fails without the fix; the other two pin
# rules that also held before it (the island holds; other scenarios keep it).


def test_islanding_enters_and_holds_island_mode(sim):
    sim.load_scenario("islanding")
    for _ in range(50):
        sim.tick()
        assert sim.state["mode"] == "ISLAND"
        assert sim.state["island_mode"] is True


def test_grid_sync_leaves_island_mode(sim):
    sim.load_scenario("islanding")
    for _ in range(50):
        sim.tick()
    sim.load_scenario("grid_sync")
    assert sim.state["mode"] == "GRID_TIE"
    assert sim.state["island_mode"] is False
    for _ in range(50):
        sim.tick()
    assert sim.state["mode"] == "GRID_TIE"
    assert sim.state["island_mode"] is False
    assert "GRID_TIE" in sim.get_status_text()


def test_a_scenario_that_says_nothing_about_the_grid_stays_islanded(sim):
    sim.load_scenario("islanding")
    sim.tick()
    sim.load_scenario("load_shedding")
    for _ in range(10):
        sim.tick()
    assert sim.state["mode"] == "ISLAND"
    assert sim.state["island_mode"] is True
