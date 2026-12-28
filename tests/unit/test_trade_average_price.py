# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""TradeExecutor.avg_fill_price is the average entry price of the open position."""

import random

import pytest

from eosim.engine.native.peripherals.actuators_finance import TradeExecutor
from eosim.engine.native.simulators.finance import FinanceSimulator

# Fills carry gauss(0, 0.001) relative slippage.
SLIPPAGE = 0.01


def _fill(trader, side, qty, price):
    trader.submit_order(side, qty, price)
    while trader._pending_orders:
        trader.simulate_tick()


@pytest.mark.parametrize(
    "orders, position, average",
    [
        ([("buy", 100, 100.0)], 100, 100.0),
        ([("buy", 100, 100.0), ("buy", 100, 200.0)], 200, 150.0),
        ([("buy", 300, 100.0), ("buy", 100, 200.0)], 400, 125.0),
        ([("sell", 100, 100.0), ("sell", 100, 200.0)], -200, 150.0),
        ([("buy", 100, 100.0), ("sell", 40, 200.0)], 60, 100.0),
        ([("buy", 100, 100.0), ("sell", 150, 200.0)], -50, 200.0),
        ([("buy", 100, 100.0), ("sell", 100, 200.0), ("buy", 10, 300.0)], 10, 300.0),
    ],
)
def test_average_entry_price(orders, position, average):
    random.seed(7)
    trader = TradeExecutor()
    for order in orders:
        _fill(trader, *order)
    assert trader.position_qty == position
    assert trader.avg_fill_price == pytest.approx(average, rel=SLIPPAGE)
    assert trader.read_reg(0x0C) == int(trader.avg_fill_price * 10000)


def test_zero_quantity_order_does_not_change_the_average():
    random.seed(7)
    trader = TradeExecutor()
    _fill(trader, "buy", 0, 50.0)
    assert trader.avg_fill_price == 0.0
    _fill(trader, "buy", 10, 100.0)
    before = trader.avg_fill_price
    _fill(trader, "buy", 0, 50.0)
    assert trader.avg_fill_price == before


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def test_simulator_pnl_uses_the_whole_cost_basis():
    random.seed(7)
    vm = FakeVM()
    sim = FinanceSimulator(vm)
    sim.setup()
    _fill(vm.peripherals["trader"], "buy", 100, 100.0)
    _fill(vm.peripherals["trader"], "buy", 100, 200.0)
    vm.peripherals["market"].set_price(200.0)
    sim.tick()
    assert sim.state["pnl"] == pytest.approx(10000, rel=0.05)
