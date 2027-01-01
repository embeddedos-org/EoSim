# SPDX-License-Identifier: MIT
"""The finance sensors' registers hold the nearest 0.0001, not the value cut off."""

import random

import pytest

from eosim.engine.native.peripherals.sensors_finance import MarketFeed, OrderBook
from eosim.engine.native.simulators.finance import FinanceSimulator

PRICE, BID, ASK, VOLUME = 0x00, 0x04, 0x08, 0x0C
SPREAD = 0x08


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


# Prices whose float is just under the decimal: int() read them one unit low.
@pytest.mark.parametrize(
    ("price", "units"),
    [
        (0.57, 5700),
        (0.69, 6900),
        (1.13, 11300),
        (1.14, 11400),
        (2.01, 20100),
        (19.99, 199900),
        (838.81, 8388100),
    ],
)
def test_price_register_reads_the_price_that_was_set(price, units):
    feed = MarketFeed()
    feed.set_price(price)
    assert feed.read_reg(PRICE) == units


# Control: prices that already read right keep their value.
@pytest.mark.parametrize(
    ("price", "units"),
    [(0.01, 100), (1.0, 10000), (100.0, 1000000), (250.55, 2505500), (1234.5678, 12345678)],
)
def test_prices_that_read_right_before_still_do(price, units):
    feed = MarketFeed()
    feed.set_price(price)
    assert feed.read_reg(PRICE) == units


def test_every_cent_price_up_to_1000_reads_back_exactly():
    feed = MarketFeed()
    wrong = []
    for cents in range(1, 100001):
        feed.set_price(cents / 100)
        if feed.read_reg(PRICE) != cents * 100:
            wrong.append(cents / 100)
    assert wrong == []


def test_bid_and_ask_registers_hold_the_nearest_unit():
    feed = MarketFeed()
    feed.set_price(19.99)
    # bid 19.980005 and ask 19.999995: the ask used to read 199999.
    assert feed.read_reg(BID) == 199800
    assert feed.read_reg(ASK) == 200000


def test_a_new_feed_reads_its_starting_values():
    """Control: 100.00 / 99.95 / 100.05 read the same as before."""
    feed = MarketFeed()
    assert [feed.read_reg(r) for r in (PRICE, BID, ASK, VOLUME)] == [1000000, 999500, 1000500, 0]


def test_volume_and_unknown_offsets_are_unchanged():
    random.seed(5)
    feed = MarketFeed()
    feed.simulate_tick()
    assert feed.read_reg(VOLUME) == feed.volume
    assert feed.read_reg(0x10) == 0
    assert OrderBook().read_reg(0x0C) == 0


def test_spread_register_before_the_first_tick():
    """Control: the starting spread of 0.10 already read 1000."""
    assert OrderBook().read_reg(SPREAD) == 1000


@pytest.mark.parametrize("ticks", [1, 2, 100])
def test_spread_register_stays_1000_once_the_book_ticks(ticks):
    random.seed(7)
    book = OrderBook()
    for _ in range(ticks):
        book.simulate_tick()
    # The level prices never move: best ask 100.05, best bid 99.95.
    assert book.spread == pytest.approx(0.10)
    assert book.read_reg(SPREAD) == 1000


def test_order_book_volume_registers_are_unchanged():
    random.seed(7)
    book = OrderBook()
    book.simulate_tick()
    assert book.read_reg(0x00) == book.total_bid_volume
    assert book.read_reg(0x04) == book.total_ask_volume


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_registers_match_the_state_the_simulator_reports(seed):
    """Firmware reading the registers sees the price, bid and ask of the state."""
    random.seed(seed)
    sim = FinanceSimulator(FakeVM())
    sim.setup()
    feed = sim.vm.peripherals["market"]
    differ = 0
    for _ in range(2000):
        sim.tick()
        for key, reg in (("price", PRICE), ("bid", BID), ("ask", ASK)):
            if feed.read_reg(reg) != round(sim.state[key] * 10000):
                differ += 1
    assert differ == 0
