# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""BLEModule advertising stops when bit 0 of the control register is cleared (#281)."""

from eosim.engine.native.peripherals.wireless import BLEModule


def test_clearing_bit0_stops_advertising_radio_enabled():
    b = BLEModule()
    b.io_handler("write32", b.base, 0b101)
    assert b.read_reg(0x00) == 0b101
    b.io_handler("write32", b.base, 0b100)
    assert b.advertising is False
    assert b.read_reg(0x00) == 0b100


def test_writing_zero_stops_advertising_and_disables():
    b = BLEModule()
    b.io_handler("write32", b.base, 0b101)
    b.io_handler("write32", b.base, 0)
    assert b.advertising is False
    assert b.read_reg(0x00) == 0


def test_advertising_can_restart_after_stop():
    """Guard: setting bit 0 again starts advertising (passes before and after the fix)."""
    b = BLEModule()
    b.io_handler("write32", b.base, 0b101)
    b.io_handler("write32", b.base, 0b100)
    b.io_handler("write32", b.base, 0b101)
    assert b.read_reg(0x00) == 0b101


def test_clearing_bit0_keeps_connection():
    """Guard: a connected link is not dropped by a control write (passes before and after the fix)."""
    b = BLEModule()
    b.io_handler("write32", b.base, 0b101)
    b.connect_peer()
    b.io_handler("write32", b.base, 0b100)
    assert b.connected is True
    assert b.read_reg(0x00) == 0b110
