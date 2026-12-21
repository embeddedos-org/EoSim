# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""LDR/STR [pc, #+/-imm12] honour the U (add/subtract) and B (byte) bits (#268)."""

from eosim.engine.native.cpu import CPUSimulator
from eosim.engine.native.memory import MemoryBus, MemoryRegion

UDF = 0xE7FFDEFE


def _run(words, entry=0):
    bus = MemoryBus()
    bus.add_region(MemoryRegion("ram", 0, 64))
    for addr, word in words.items():
        bus.write32(addr, word)
    cpu = CPUSimulator("arm")
    cpu.memory = bus
    cpu.reset(entry)
    cpu.run(max_cycles=16)
    return cpu, bus


def test_ldr_negative_offset_subtracts():
    # 0x08: LDR r0, [pc, #-12] -> 0x08 + 8 - 12 = 0x04
    cpu, _ = _run(
        {0x00: 0x11111111, 0x04: 0x22222222, 0x08: 0xE51F000C, 0x0C: UDF, 0x1C: 0x44444444},
        entry=0x08,
    )
    assert cpu.state.regs[0] == 0x22222222


def test_ldrb_loads_one_byte():
    # 0x00: LDRB r2, [pc, #0] -> byte at 0x08
    cpu, _ = _run({0x00: 0xE5DF2000, 0x04: UDF, 0x08: 0xAABBCCDD})
    assert cpu.state.regs[2] == 0xDD


def test_ldrb_negative_offset():
    # 0x08: LDRB r1, [pc, #-11] -> 0x08 + 8 - 11 = 0x05, second byte of 0x04's word
    cpu, _ = _run({0x04: 0x44332211, 0x08: 0xE55F100B, 0x0C: UDF}, entry=0x08)
    assert cpu.state.regs[1] == 0x22


def test_str_negative_offset_subtracts():
    # MOV r3, #0xAB ; STR r3, [pc, #-4] -> 0x04 + 8 - 4 = 0x08 (overwrites the UDF)
    cpu, bus = _run({0x00: 0xE3A030AB, 0x04: 0xE50F3004, 0x08: UDF, 0x0C: UDF})
    assert bus.read32(0x08) == 0xAB
    assert bus.read32(0x10) == 0


def test_strb_writes_one_byte():
    # MOV r3, #0xAB ; STRB r3, [pc, #0] -> 0x04 + 8 = 0x0C, low byte only
    cpu, bus = _run({0x00: 0xE3A030AB, 0x04: 0xE5CF3000, 0x08: UDF, 0x0C: 0x11223344})
    assert bus.read32(0x0C) == 0x112233AB


def test_ldr_positive_offset_unchanged():
    """Guard: LDR r1, [pc, #+4] already loaded the right word (passes before the fix too)."""
    cpu, _ = _run({0x0C: 0xE59F1004, 0x10: UDF, 0x18: 0x33333333}, entry=0x0C)
    assert cpu.state.regs[1] == 0x33333333
