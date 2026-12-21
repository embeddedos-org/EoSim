# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""earnings_report raises volatility at the earnings event, not at load (#247)."""

import random

import pytest

from eosim.engine.native.simulators.finance import FinanceSimulator

EVENT_TICK = FinanceSimulator.SCENARIOS["earnings_report"]["event_tick"]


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


def test_volatility_is_unchanged_until_the_event(sim):
    market = sim.vm.peripherals["market"]
    before = market.volatility
    assert before == pytest.approx(0.02)
    sim.load_scenario("earnings_report")
    assert market.volatility == before
    for _ in range(EVENT_TICK):
        sim.tick()
        assert market.volatility == before


def test_event_tick_gaps_the_price_and_spikes_volatility(sim):
    """Guard: the event still applies the gap and the spike (it did before the fix)."""
    market = sim.vm.peripherals["market"]
    sim.load_scenario("earnings_report")
    for _ in range(EVENT_TICK):
        sim.tick()
    price_before = market.price
    sim.tick()
    assert market.volatility == pytest.approx(0.03)
    # The 8 % gap, plus at most one tick of noise.
    assert market.price / price_before == pytest.approx(1.08, abs=0.01)


def test_bull_market_still_sets_its_volatility_at_load(sim):
    """Guard: scenarios whose volatility is a regime still apply it at load."""
    sim.load_scenario("bull_market")
    assert sim.vm.peripherals["market"].volatility == pytest.approx(0.015)
