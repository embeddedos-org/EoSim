# SPDX-License-Identifier: MIT
"""Regression test: the cold_start scenario keeps its sub-zero coolant temperature."""

import random
import struct

import pytest

from eosim.engine.native.simulators.vehicle import VehicleSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _run(seed, ticks=50):
    random.seed(seed)
    sim = VehicleSimulator(FakeVM())
    sim.setup()
    sim.load_scenario("cold_start")
    temps = []
    for _ in range(ticks):
        sim.tick()
        temps.append(sim.state["coolant_temp_c"])
    return sim, temps


@pytest.mark.parametrize("seed", range(200))
def test_cold_start_coolant_stays_below_zero(seed):
    target = VehicleSimulator.SCENARIOS["cold_start"]["coolant_temp"]
    sim, temps = _run(seed)
    # The vehicle stands still in cold_start, so only the sensor's random
    # drift moves the coolant temperature, and never below where it started.
    assert sim.state["speed_kmh"] == 0
    assert all(target <= t < 0 for t in temps), temps
    assert sim.vm.peripherals["temp_coolant"].temperature < 0


def test_cold_start_can_frame_carries_the_sub_zero_temperature():
    random.seed(0)
    sim = VehicleSimulator(FakeVM())
    sim.setup()
    sim.load_scenario("cold_start")
    can = sim.vm.peripherals["can0"]
    sent = []
    can.inject_message = lambda can_id, data: sent.append((can_id, data))
    for _ in range(10):
        sim.tick()
    frames = [data for can_id, data in sent if can_id == 0x600]
    assert frames
    # Byte 2 of frame 0x600 is the coolant temperature plus 40.
    _, coolant_plus_40, _ = struct.unpack("<HBB", frames[-1])
    assert coolant_plus_40 - 40 < 0


@pytest.mark.parametrize("seed", range(50))
@pytest.mark.parametrize("scenario", ["ota_update", "highway_cruise", "city_driving"])
def test_warm_scenarios_keep_the_zero_floor(scenario, seed):
    random.seed(seed)
    sim = VehicleSimulator(FakeVM())
    sim.setup()
    sim.load_scenario(scenario)
    for _ in range(1000):
        sim.tick()
        assert sim.state["coolant_temp_c"] >= 0


@pytest.mark.parametrize("seed", range(50))
def test_scenario_after_cold_start_starts_from_the_cold_coolant(seed):
    random.seed(seed)
    sim = VehicleSimulator(FakeVM())
    sim.setup()
    sim.load_scenario("cold_start")
    for _ in range(20):
        sim.tick()
    start = sim.vm.peripherals["temp_coolant"].temperature
    sim.load_scenario("ota_update")
    for _ in range(200):
        sim.tick()
        assert sim.vm.peripherals["temp_coolant"].temperature >= start
    assert sim.vm.peripherals["temp_coolant"].min_c == start
