# SPDX-License-Identifier: MIT
"""32-bit access to the last bytes of a memory region."""

import pytest

from eosim.engine.native import VirtualMachine
from eosim.engine.native.memory import MemoryBus, MemoryRegion

BASE = 0x1000


def bus_with(*regions):
    bus = MemoryBus()
    for region in regions:
        bus.add_region(region)
    return bus


@pytest.mark.parametrize("tail, word", [(1, 0x00000004), (2, 0x00000403), (3, 0x00040302)])
def test_read_returns_the_bytes_that_exist(tail, word):
    bus = bus_with(MemoryRegion("rom", BASE, 4, bytearray([1, 2, 3, 4])))
    assert bus.read32(BASE + 4 - tail) == word


def test_word_across_two_regions():
    bus = bus_with(MemoryRegion("low", BASE, 6), MemoryRegion("high", BASE + 6, 6))
    bus.write32(BASE + 4, 0x44332211)
    assert bus.read32(BASE + 4) == 0x44332211
    assert [bus.read8(BASE + 4 + i) for i in range(4)] == [0x11, 0x22, 0x33, 0x44]


def test_write_past_the_end_keeps_what_fits_and_respects_readonly():
    bus = bus_with(
        MemoryRegion("ram", BASE, 6), MemoryRegion("rom", BASE + 6, 4, bytearray(4), readonly=True)
    )
    bus.write32(BASE + 4, 0x44332211)
    assert bus.read32(BASE + 4) == 0x00002211


def test_firmware_can_load_its_last_partial_word():
    """An image whose size is not a multiple of 4 ends in a partial word."""
    program = [0xE59F0000, 0xE7FFDEFE]  # LDR r0, [pc, #0] (the word after UDF); UDF
    image = b"".join(w.to_bytes(4, "little") for w in program) + b"OK"
    vm = VirtualMachine(arch="arm", ram_mb=1)
    vm.load_binary(image)
    assert vm.run()["success"] is True
    assert vm.cpu.state.regs[0] == int.from_bytes(b"OK", "little")
