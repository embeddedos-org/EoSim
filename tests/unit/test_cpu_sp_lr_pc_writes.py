# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""MOV/LDR into r13, r14 and r15 change SP, LR and PC; STR of them stores those (#269)."""

from eosim.engine.native.cpu import CPUSimulator
from eosim.engine.native.memory import MemoryBus, MemoryRegion

UDF = 0xE7FFDEFE
BX_LR = 0xE12FFF1E
MOV_R0_7 = 0xE3A00007


def _run(words, entry=0):
    bus = MemoryBus()
    bus.add_region(MemoryRegion("ram", 0, 0x100))
    for addr, word in words.items():
        bus.write32(addr, word)
    cpu = CPUSimulator("arm")
    cpu.memory = bus
    cpu.reset(entry)
    cpu.run(max_cycles=20)
    return cpu, bus


def test_mov_lr_then_bx_lr_returns_there():
    # MOV lr, #0x40 ; BX lr ; UDF  ...  0x40: MOV r0, #7 ; UDF
    cpu, _ = _run({0x00: 0xE3A0E040, 0x04: BX_LR, 0x08: UDF, 0x40: MOV_R0_7, 0x44: UDF})
    assert cpu.state.lr == 0x40
    assert cpu.state.regs[0] == 7
    assert cpu.state.pc == 0x48  # halted after the UDF at 0x44


def test_mov_pc_branches():
    # MOV pc, #0x40 ; UDF  ...  0x40: MOV r0, #7 ; UDF
    cpu, _ = _run({0x00: 0xE3A0F040, 0x04: UDF, 0x40: MOV_R0_7, 0x44: UDF})
    assert cpu.state.regs[0] == 7
    assert cpu.state.pc == 0x48


def test_mov_sp_sets_stack_pointer():
    # MOV sp, #0x80 ; UDF
    cpu, _ = _run({0x00: 0xE3A0D080, 0x04: UDF})
    assert cpu.state.sp == 0x80


def test_ldr_pc_loads_a_branch_target():
    # 0x00: LDR pc, [pc, #0] -> loads the word at 0x08 (0x40) into pc
    cpu, _ = _run({0x00: 0xE59FF000, 0x04: UDF, 0x08: 0x40, 0x40: MOV_R0_7, 0x44: UDF})
    assert cpu.state.regs[0] == 7


def test_str_lr_stores_the_link_register():
    # STR lr, [pc, #4] -> 0x00 + 8 + 4 = 0x0C ; UDF, with LR set directly
    bus = MemoryBus()
    bus.add_region(MemoryRegion("ram", 0, 0x100))
    bus.write32(0x00, 0xE58FE004)
    bus.write32(0x04, UDF)
    cpu = CPUSimulator("arm")
    cpu.memory = bus
    cpu.reset(0)
    cpu.state.lr = 0x1234
    cpu.run(max_cycles=20)
    assert bus.read32(0x0C) == 0x1234


def test_low_registers_unchanged():
    """Guard: r0-r12 were already written to regs[] (passes before the fix too)."""
    cpu, _ = _run({0x00: 0xE3A0C0AB, 0x04: UDF})  # MOV r12, #0xAB
    assert cpu.state.regs[12] == 0xAB
