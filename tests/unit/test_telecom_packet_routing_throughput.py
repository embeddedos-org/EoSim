# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests: packet_routing reports its configured throughput (#340)."""

import random

import pytest

from eosim.engine.native.simulators.telecom import TelecomSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _telecom(seed):
    random.seed(seed)
    sim = TelecomSimulator(FakeVM())
    sim.setup()
    return sim


@pytest.mark.parametrize("configured", [1000, 5000])
@pytest.mark.parametrize("seed", range(3))
def test_packet_routing_reports_the_configured_throughput(monkeypatch, seed, configured):
    monkeypatch.setitem(TelecomSimulator.SCENARIOS["packet_routing"], "throughput_mbps", configured)
    sim = _telecom(seed)
    sim.load_scenario("packet_routing")
    for _ in range(200):
        sim.tick()
        # noise is gauss(0, 20); 150 Mbps is 7.5 sigma
        assert abs(sim.state["throughput_mbps"] - configured) < 150


@pytest.mark.parametrize("scenario", ["baseband_init", "handover", "qos_test", "spectrum_scan"])
def test_other_scenarios_keep_the_snr_based_throughput(scenario):
    """Guard: throughput still follows the SNR elsewhere (passes on unfixed code too)."""
    sim = _telecom(0)
    sim.load_scenario(scenario)
    for _ in range(100):
        sim.tick()
        # noise is gauss(0, 10); 80 Mbps is 8 sigma
        assert abs(sim.state["throughput_mbps"] - sim.state["snr_db"] * 50) < 80
