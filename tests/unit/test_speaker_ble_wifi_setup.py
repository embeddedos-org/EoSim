# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests: the ble_setup scenario sets up WiFi (#335)."""

import random

from eosim.engine.native.simulators.speaker import SmartSpeakerSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _speaker():
    random.seed(0)
    sim = SmartSpeakerSimulator(FakeVM())
    sim.setup()
    return sim


def test_ble_setup_joins_wifi_after_the_ble_peer_connects():
    sim = _speaker()
    wifi = sim.vm.peripherals["wifi0"]
    sim.load_scenario("ble_setup")

    for _ in range(22):  # steps 0-21: the BLE peer connects at step 21
        sim.tick()
    assert sim.state["ble_connected"] is True
    assert sim.state["wifi_connected"] is False

    sim.tick()  # step 22
    assert wifi.connected is True
    assert sim.state["wifi_connected"] is True

    for _ in range(1000):
        sim.tick()
    assert wifi.connected is True
    assert sim.state["wifi_connected"] is True
    assert sim.state["ble_connected"] is True


def test_ble_setup_does_not_join_wifi_before_provisioning():
    """Guard: WiFi stays down until the BLE peer has connected (passes on unfixed code too)."""
    sim = _speaker()
    sim.load_scenario("ble_setup")
    assert sim.vm.peripherals["ble0"].advertising is True
    for _ in range(22):
        sim.tick()
        assert sim.vm.peripherals["wifi0"].connected is False
