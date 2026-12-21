# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Modbus controllers ignore negative addresses; TCP holding registers are 16-bit (#283)."""

from eosim.engine.native.peripherals.buses import ModbusController
from eosim.engine.native.peripherals.buses_industrial import ModbusTCPController


def test_rtu_write_holding_negative_address_writes_nothing():
    m = ModbusController()
    m.write_holding(-1, [0x1234])
    assert m.registers == [0] * 256


def test_rtu_write_holding_straddling_zero_writes_only_valid_part():
    m = ModbusController()
    m.write_holding(-1, [0x1111, 0x2222])
    assert m.registers[0] == 0x2222
    assert m.registers[255] == 0


def test_rtu_write_coil_negative_address_writes_nothing():
    m = ModbusController()
    m.write_coil(-256, True)
    m.write_coil(-1, True)
    assert m.coils == [False] * 256


def test_rtu_read_coil_negative_address_is_false():
    m = ModbusController()
    m.coils[255] = True
    assert m.read_coil(-1) is False


def test_tcp_write_holding_masks_to_16_bits():
    t = ModbusTCPController()
    t.write_holding(0, [70000, -5, 0xFFFF])
    assert t.registers[0:3] == [70000 & 0xFFFF, 0xFFFB, 0xFFFF]


def test_tcp_write_holding_negative_address_writes_nothing():
    t = ModbusTCPController()
    t.write_holding(-3, [7])
    assert t.registers == [0] * 256


def test_in_range_writes_unchanged():
    """Guard: in-range writes and the top address still work (passes before and after the fix)."""
    m = ModbusController()
    m.write_holding(255, [1, 2])
    m.write_coil(0, True)
    assert m.registers[255] == 1
    assert m.read_coil(0) is True
    assert m.transaction_count == 2
    t = ModbusTCPController()
    t.write_holding(254, [5, 6, 7])
    assert t.read_holding(254, 2) == [5, 6]
