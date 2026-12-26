# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""payment_process counts its one payment once (#263)."""

import random

from eosim.engine.native.simulators.retail import RetailSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _sim(scenario):
    random.seed(1)
    s = RetailSimulator(FakeVM())
    s.setup()
    s.load_scenario(scenario)
    return s


def test_payment_process_counts_one_transaction():
    s = _sim("payment_process")
    for _ in range(100):
        s.tick()
    assert s.state["transactions_count"] == 1
    assert s.state["payment_pending"] is False


def test_payment_is_pending_then_completes_on_the_sixth_tick():
    """Guard: the pending window (ticks 1-5) and completion tick are unchanged."""
    s = _sim("payment_process")
    for _ in range(5):
        s.tick()
        assert s.state["payment_pending"] is True
        assert s.state["transactions_count"] == 0
    s.tick()
    assert s.state["payment_pending"] is False
    assert s.state["transactions_count"] == 1


def test_checkout_transaction_still_counts_one():
    """Guard: checkout_transaction already counted once."""
    s = _sim("checkout_transaction")
    for _ in range(100):
        s.tick()
    assert s.state["transactions_count"] == 1
