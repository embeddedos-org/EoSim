# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests for #291: get_history(last_n=0) must return no entries."""

import pytest

from eosim.digital_twin.twin import DigitalTwin


class _CountingSim:
    def __init__(self):
        self.n = 0

    def tick(self):
        self.n += 1

    def get_state(self):
        self.n += 1
        return {"n": self.n}


def _twin_with(entries):
    twin = DigitalTwin("t", _CountingSim())
    for _ in range(entries):
        twin.sync()
    return twin


@pytest.mark.parametrize("last_n", [0, -1, -3])
def test_non_positive_last_n_returns_nothing(last_n):
    assert _twin_with(5).get_history(last_n=last_n) == []


def test_positive_last_n_returns_newest_entries():
    """Guard: positive counts keep returning the newest entries, oldest first
    (also true before the fix)."""
    twin = _twin_with(5)
    assert [s["n"] for s in twin.get_history(last_n=2)] == [4, 5]
    assert [s["n"] for s in twin.get_history(last_n=10)] == [1, 2, 3, 4, 5]
    assert len(twin.get_history()) == 5
