# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""CPUSimulator.run() counts the instruction that halts the core (#267)."""

import struct

from eosim.engine.native.cpu import CPUSimulator
from eosim.engine.native.memory import MemoryBus, MemoryRegion

MOV_R0_1 = 0xE3A00001
MOV_R1_2 = 0xE3A01002
UDF = 0xE7FFDEFE
UNDEFINED = 0xE0810002  # ADD r0, r1, r2: not decoded by this engine


def _cpu(*words):
    bus = MemoryBus()
    bus.add_region(MemoryRegion("ram", 0, 64))
    bus.load_binary(0, struct.pack("<%dI" % len(words), *words))
    cpu = CPUSimulator("arm")
    cpu.memory = bus
    cpu.reset(0)
    return cpu


def test_halting_udf_is_counted():
    cpu = _cpu(MOV_R0_1, MOV_R1_2, UDF)
    assert cpu.run() == 3
    assert cpu.state.cycles == 3
    assert cpu.state.halted


def test_undefined_opcode_is_counted():
    cpu = _cpu(MOV_R0_1, UNDEFINED)
    assert cpu.run() == 2
    assert cpu.state.cycles == 2
    assert cpu.undefined_count == 1


def test_breakpoint_stops_before_its_instruction():
    """Guard: a breakpoint retires nothing, so it is not counted (passes before the fix too)."""
    cpu = _cpu(MOV_R0_1, MOV_R1_2, UDF)
    cpu.breakpoints.add(4)
    assert cpu.run() == 1
    assert cpu.state.cycles == 1
    assert cpu.state.regs[1] == 0


def test_budget_limit_counts_every_instruction():
    """Guard: a run stopped by max_cycles was already counted correctly."""
    cpu = _cpu(MOV_R0_1, MOV_R1_2, UDF)
    assert cpu.run(max_cycles=2) == 2
    assert not cpu.state.halted
