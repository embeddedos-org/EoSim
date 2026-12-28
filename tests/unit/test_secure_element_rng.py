# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""SecureElement's random-number register gives a new word per read."""

import random

from eosim.engine.native import VirtualMachine
from eosim.engine.native.peripherals.composites_advanced import SecureElement

BASE = 0x40510300


def _words(seed, n=8):
    random.seed(seed)
    vm = VirtualMachine(ram_mb=1)
    vm.add_peripheral("se0", SecureElement("se0", BASE))
    return [vm.bus.read32(BASE) for _ in range(n)]


def test_each_read_returns_a_new_word_without_ticks():
    words = _words(5)
    assert len(set(words)) == len(words)
    assert all(0 <= w <= 0xFFFFFFFF for w in words)


def test_sequence_is_reproducible_with_a_seed():
    assert _words(5) == _words(5)
    assert _words(5) != _words(6)


def test_reading_the_key_count_draws_no_random_number():
    se = SecureElement()
    se.keys_stored = 3
    random.seed(1)
    state = random.getstate()
    assert se.read_reg(0x04) == 3
    assert random.getstate() == state
