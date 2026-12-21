# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""The finance simulator's spread is the spread of the bid and ask it reports (#246)."""

import random

import pytest

from eosim.engine.native.simulators.finance import FinanceSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


@pytest.fixture
def sim():
    random.seed(1)
    s = FinanceSimulator(FakeVM())
    s.setup()
    return s


def run(sim, scenario, ticks):
    sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()
        assert sim.state["spread"] == pytest.approx(sim.state["ask"] - sim.state["bid"], abs=2e-4)


def test_bull_market_spread_widens_with_the_price(sim):
    run(sim, "bull_market", 1000)
    # The control: the price has moved well away from 100.
    assert sim.state["price"] > 150
    assert sim.state["spread"] == pytest.approx(sim.state["price"] * 0.001, abs=2e-4)


def test_flash_crash_spread_narrows_with_the_price(sim):
    run(sim, "flash_crash", 120)
    assert sim.state["price"] < 95
    assert sim.state["spread"] < 0.095


def test_orderbook_peripheral_is_unchanged(sim):
    """Guard: the order book's own levels and spread register are left as they were."""
    sim.load_scenario("bull_market")
    for _ in range(10):
        sim.tick()
    assert sim.vm.peripherals["orderbook"].spread == pytest.approx(0.10)
