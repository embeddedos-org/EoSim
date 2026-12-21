# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""SPIDevice reads back its clock divider (0x08) and slave select (0x0C) (#282)."""

from eosim.engine.native.peripherals import SPIDevice


def test_reset_values_read_back():
    spi = SPIDevice()
    assert spi.io_handler("read32", spi.base + 0x08, 0) == 1
    assert spi.io_handler("read32", spi.base + 0x0C, 0) == 0xFF


def test_clock_divider_reads_back_what_was_written():
    spi = SPIDevice()
    spi.io_handler("write32", spi.base + 0x08, 16)
    assert spi.io_handler("read32", spi.base + 0x08, 0) == 16


def test_clock_divider_zero_reads_back_as_one():
    spi = SPIDevice()
    spi.io_handler("write32", spi.base + 0x08, 0)
    assert spi.io_handler("read32", spi.base + 0x08, 0) == 1


def test_slave_select_read_modify_write():
    spi = SPIDevice()
    spi.io_handler("write32", spi.base + 0x0C, 0xFE)
    cs = spi.io_handler("read32", spi.base + 0x0C, 0)
    spi.io_handler("write32", spi.base + 0x0C, cs & ~0x02 & 0xFF)
    assert spi.io_handler("read32", spi.base + 0x0C, 0) == 0xFC


def test_divider_and_select_reads_do_not_touch_transfer_state():
    """Guard: status/data registers behave as before (passes before and after the fix)."""
    spi = SPIDevice()
    spi.io_handler("write32", spi.base + 0x04, 1)
    spi.io_handler("write32", spi.base + 0x00, 0x5A)
    spi.io_handler("read32", spi.base + 0x08, 0)
    spi.io_handler("read32", spi.base + 0x0C, 0)
    assert spi.read_reg(0x04) == 0b11
    assert spi.read_reg(0x00) == 0xA5
