# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""ARINC429.send_word produces words with odd parity in bit 32."""

import pytest

from eosim.engine.native.peripherals.buses import ARINC429

PARITY = 1 << 31


@pytest.mark.parametrize("ssm", range(4))
@pytest.mark.parametrize("data", [0, 1, 3, 0x12345, 0x7FFFF])
@pytest.mark.parametrize("label", [0, 0o203, 0o377])
def test_every_word_has_odd_parity_and_unchanged_fields(label, data, ssm):
    bus = ARINC429()
    bus.send_word(label, 1, data, ssm)
    word = bus.tx_labels[-1]
    assert bin(word).count("1") % 2 == 1
    assert word < 1 << 32
    assert word & ~PARITY == label | 1 << 8 | data << 10 | ssm << 29


def test_parity_bit_is_set_only_when_needed():
    bus = ARINC429()
    bus.send_word(0b1, 0, 0, 0)
    bus.send_word(0b11, 0, 0, 0)
    assert list(bus.tx_labels) == [0b1, PARITY | 0b11]


def test_raw_transmit_register_is_not_altered():
    bus = ARINC429()
    bus.write_reg(0x10, 0b11)
    assert bus.tx_labels[-1] == 0b11
