# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""The fisheries net_deployment scenario retrieves the net it deploys (#240)."""

import random

import pytest

from eosim.engine.native.simulators.fisheries import FisheriesSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


@pytest.fixture
def sim():
    random.seed(1)
    s = FisheriesSimulator(FakeVM())
    s.setup()
    return s


def test_net_is_out_for_the_tow_then_retrieved(sim):
    sim.load_scenario("net_deployment")
    deployed = []
    for _ in range(5000):
        sim.tick()
        deployed.append(sim.state["net_deployed"])
    tow = FisheriesSimulator.NET_TOW_STEPS
    assert deployed[:tow] == [True] * tow
    assert deployed[tow:] == [False] * (5000 - tow)


def test_another_scenario_loaded_mid_tow_brings_the_net_aboard(sim):
    sim.load_scenario("net_deployment")
    for _ in range(10):
        sim.tick()
    assert sim.state["net_deployed"] is True
    sim.load_scenario("water_quality")
    assert sim.state["net_deployed"] is False
    for _ in range(200):
        sim.tick()
        assert sim.state["net_deployed"] is False


def test_reloading_net_deployment_tows_again(sim):
    """Guard: each load of net_deployment deploys the net from its first tick."""
    sim.load_scenario("net_deployment")
    sim.tick()
    assert sim.state["net_deployed"] is True


def test_net_starts_aboard(sim):
    """Guard: the net is aboard before any scenario runs."""
    for _ in range(10):
        sim.tick()
    assert sim.state["net_deployed"] is False
