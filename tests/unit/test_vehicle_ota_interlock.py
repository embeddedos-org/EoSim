# SPDX-License-Identifier: MIT
"""The vehicle's ota_update scenario is an interlock: accepted only at rest (#216)."""

import random

import pytest

from eosim.engine.native.simulators.vehicle import VehicleSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _vehicle(seed=1):
    random.seed(seed)
    sim = VehicleSimulator(FakeVM())
    sim.setup()
    return sim


def _at_speed(seed=1, ticks=600):
    sim = _vehicle(seed)
    sim.load_scenario("highway_cruise")
    for _ in range(ticks):
        sim.tick()
    assert sim.state["speed_kmh"] > 50
    return sim


def test_no_update_state_before_any_scenario():
    sim = _vehicle()
    assert sim.state["ota_state"] == ""


def test_update_is_accepted_at_rest_in_park():
    sim = _vehicle()
    sim.load_scenario("ota_update")
    assert sim.scenario == "ota_update"
    assert sim.state["scenario"] == "ota_update"
    assert sim.state["ota_state"] == "active"
    for _ in range(300):
        sim.tick()
    assert sim.state["speed_kmh"] == 0
    assert sim.state["gear"] == "P"
    assert sim.state["ota_state"] == "active"


@pytest.mark.parametrize("seed", range(20))
def test_update_is_refused_while_moving(seed):
    sim = _at_speed(seed)
    sim.load_scenario("ota_update")
    assert sim.state["ota_state"] == "refused_moving"
    # The drive that was running is still the scenario, in both places.
    assert sim.scenario == "highway_cruise"
    assert sim.state["scenario"] == "highway_cruise"


def test_a_refused_update_changes_nothing_about_the_drive():
    refused = _at_speed(seed=3)
    control = _at_speed(seed=3)
    refused.load_scenario("ota_update")
    assert refused.state["ota_state"] == "refused_moving"
    for _ in range(200):
        refused.tick()
        control.tick()
        assert refused.state["speed_kmh"] == control.state["speed_kmh"]
        assert refused.state["throttle_pct"] == control.state["throttle_pct"]
    assert refused.state["ota_state"] == "refused_moving"


@pytest.mark.parametrize("speed", [0.1, 0.5, 0.9])
def test_update_is_refused_at_walking_pace_although_the_gear_reads_park(speed):
    # Below 1 km/h the gear reads "P"; the vehicle is still moving. 0.1 is the
    # smallest speed the simulator reports (it rounds to one decimal).
    sim = _vehicle()
    sim.state["speed_kmh"] = speed
    assert sim.state["gear"] == "P"
    sim.load_scenario("ota_update")
    assert sim.state["ota_state"] == "refused_moving"
    assert sim.scenario == ""


def test_update_is_refused_out_of_park_at_zero_speed():
    sim = _vehicle()
    sim.state["gear"] = "1"
    sim.load_scenario("ota_update")
    assert sim.state["ota_state"] == "refused_moving"
    assert sim.scenario == ""


def test_a_refused_update_leaves_the_coolant_floor_alone():
    sim = _at_speed()
    floor = sim.vm.peripherals["temp_coolant"].min_c
    sim.vm.peripherals["temp_coolant"].min_c = floor - 7  # a marker value
    sim.load_scenario("ota_update")
    assert sim.vm.peripherals["temp_coolant"].min_c == floor - 7


def test_a_throttle_request_during_the_update_does_not_move_the_vehicle():
    sim = _vehicle()
    sim.load_scenario("ota_update")
    throttle = sim.vm.peripherals["throttle"]
    for _ in range(100):
        throttle.write_reg(0x00, 100 * 100)  # firmware asks for full throttle
        sim.tick()
        assert sim.state["speed_kmh"] == 0
        assert sim.state["throttle_pct"] == 0
    assert sim.state["ota_state"] == "active"


def test_the_next_scenario_ends_the_update():
    sim = _vehicle()
    sim.load_scenario("ota_update")
    sim.load_scenario("highway_cruise")
    assert sim.state["ota_state"] == ""
    for _ in range(100):
        sim.tick()
    assert sim.state["speed_kmh"] > 0


def test_a_later_scenario_clears_a_refusal():
    sim = _at_speed()
    sim.load_scenario("ota_update")
    assert sim.state["ota_state"] == "refused_moving"
    sim.load_scenario("city_driving")
    assert sim.state["ota_state"] == ""


def test_the_vehicle_can_stop_and_then_update():
    sim = _at_speed()
    sim.load_scenario("emergency_braking")
    for _ in range(400):
        sim.tick()
    assert sim.state["speed_kmh"] == 0
    sim.load_scenario("ota_update")
    assert sim.state["ota_state"] == "active"
    assert sim.scenario == "ota_update"


def test_an_unknown_scenario_does_not_touch_the_update_state():
    sim = _vehicle()
    sim.load_scenario("ota_update")
    sim.load_scenario("no_such_scenario")
    assert sim.state["ota_state"] == "active"
    assert sim.scenario == "ota_update"


def test_a_refused_update_does_not_release_the_brake():
    sim = _at_speed()
    sim.load_scenario("emergency_braking")
    for _ in range(5):
        sim.tick()
    assert sim.state["speed_kmh"] > 0
    brake = sim.vm.peripherals["brake"]
    assert brake.target_pct == 100
    step = sim._scenario_step
    sim.load_scenario("ota_update")
    assert sim.state["ota_state"] == "refused_moving"
    assert sim.scenario == "emergency_braking"
    assert brake.target_pct == 100
    assert sim._scenario_step == step


def test_a_refusal_stays_until_a_scenario_is_loaded_even_at_rest():
    # ota_state records the answer to the last load, not the vehicle's state:
    # a refused update is not started later by the vehicle coming to rest.
    sim = _at_speed()
    sim.load_scenario("emergency_braking")
    for _ in range(5):
        sim.tick()
    sim.load_scenario("ota_update")
    for _ in range(400):
        sim.tick()
    assert sim.state["speed_kmh"] == 0
    assert sim.state["ota_state"] == "refused_moving"
    assert sim.scenario == "emergency_braking"
    sim.load_scenario("ota_update")
    assert sim.state["ota_state"] == "active"


def test_update_is_refused_when_the_speed_is_not_known():
    # After reset() the state is empty until setup() (#150): no standstill
    # can be shown, so the update is not accepted.
    sim = _vehicle()
    sim.reset()
    sim.load_scenario("ota_update")
    assert sim.state["ota_state"] == "refused_moving"
    assert sim.scenario == ""

    never_set_up = VehicleSimulator(FakeVM())
    never_set_up.load_scenario("ota_update")
    assert never_set_up.state["ota_state"] == "refused_moving"
    assert never_set_up.scenario == ""


def test_an_open_throttle_reads_closed_as_soon_as_the_update_is_accepted():
    # At rest in park with the throttle left open by the caller: the hold
    # starts at the accepted load, before any tick runs.
    sim = _vehicle()
    throttle = sim.vm.peripherals["throttle"]
    throttle.target_pct = 40
    throttle.position_pct = 20.0
    sim.load_scenario("ota_update")
    assert sim.state["ota_state"] == "active"
    assert throttle.target_pct == 0
    assert throttle.position_pct == 0.0


def test_a_refused_update_does_not_close_the_throttle():
    sim = _at_speed()
    throttle = sim.vm.peripherals["throttle"]
    before = (throttle.target_pct, throttle.position_pct)
    assert before != (0, 0.0)
    sim.load_scenario("ota_update")
    assert sim.state["ota_state"] == "refused_moving"
    assert (throttle.target_pct, throttle.position_pct) == before
