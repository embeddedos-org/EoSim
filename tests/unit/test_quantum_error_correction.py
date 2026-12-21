# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""The error_correction scenario lowers error_rate (#261)."""

import random

import pytest

from eosim.engine.native.simulators.quantum import QuantumSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _trace(scenario, ticks=200, seed=7):
    random.seed(seed)
    s = QuantumSimulator(FakeVM())
    s.setup()
    s.load_scenario(scenario)
    rates = []
    for _ in range(ticks):
        s.tick()
        rates.append(s.state["error_rate"])
    return s, rates


def test_error_correction_lowers_error_rate_by_ten_percent():
    _, base = _trace("qubit_init")
    _, corrected = _trace("error_correction")
    for b, c in zip(base, corrected):
        assert c == pytest.approx(max(0.0001, b * 0.9))
        assert c < b


def test_error_correction_reports_its_rate_in_state():
    s, rates = _trace("error_correction", ticks=1)
    fidelity_rate = 1 - s.state["gate_fidelity_pct"] / 100
    assert s.state["error_rate"] == pytest.approx(fidelity_rate * 0.9)
    assert rates[0] == s.state["error_rate"]


def test_other_scenarios_keep_the_fidelity_derived_rate():
    """Guard: outside error_correction the rate is 1 - fidelity, as before."""
    s, _ = _trace("gate_sequence", ticks=50)
    assert s.state["error_rate"] == pytest.approx(1 - s.state["gate_fidelity_pct"] / 100)
