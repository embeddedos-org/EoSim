# SPDX-License-Identifier: MIT
"""A fault injected by one medical scenario ends when another one is loaded."""

import random

from eosim.engine.native.simulators import SimulatorFactory


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _sim(seed=0):
    random.seed(seed)
    return SimulatorFactory.create("medical_monitor", FakeVM())


def _run(sim, ticks, scenario=None):
    if scenario:
        sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()
    return sim.state


def test_probe_is_reconnected():
    sim = _sim()
    assert _run(sim, 40, "sensor_disconnect")["alarm"] == "SENSOR_DISCONNECT"
    state = _run(sim, 1, "normal_monitoring")
    assert state["sensor_connected"] is True
    assert state["heart_rate"] > 0 and state["spo2"] > 0
    assert state["alarm"] == "NONE"


def test_pump_line_is_cleared():
    sim = _sim()
    assert _run(sim, 60, "pump_occlusion")["alarm"] == "PUMP_OCCLUSION"
    assert _run(sim, 1, "normal_monitoring")["alarm"] == "NONE"
    assert sim.vm.peripherals["pump0"].occlusion is False


def test_mains_power_returns():
    sim = _sim()
    assert _run(sim, 5, "battery_failover")["on_battery"] is True
    assert _run(sim, 1, "normal_monitoring")["on_battery"] is False
    assert sim.vm.peripherals["bms0"].current_ma == 0


def test_an_occlusion_set_by_the_caller_is_kept():
    sim = _sim()
    sim.vm.peripherals["pump0"].occlusion = True
    assert _run(sim, 1, "normal_monitoring")["alarm"] == "PUMP_OCCLUSION"
