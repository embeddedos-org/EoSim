# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Byte and unaligned accesses to peripheral registers use byte lanes (#270)."""

import pytest

from eosim.engine.native import VirtualMachine

GPIO_OUT = 0x40010004
UART_DR = 0x40000000


@pytest.fixture
def bus():
    return VirtualMachine(ram_mb=1).bus


def test_byte_reads_return_one_lane_each(bus):
    bus.write32(GPIO_OUT, 0x12345678)
    assert [bus.read8(GPIO_OUT + i) for i in range(4)] == [0x78, 0x56, 0x34, 0x12]


def test_byte_write_changes_only_its_lane(bus):
    bus.write32(GPIO_OUT, 0x12345678)
    bus.write8(GPIO_OUT, 0xABCD)  # a store carrying more than 8 bits
    assert bus.read32(GPIO_OUT) == 0x123456CD
    bus.write8(GPIO_OUT + 3, 0xEE)
    assert bus.read32(GPIO_OUT) == 0xEE3456CD


def test_unaligned_word_spans_two_registers_like_ram(bus):
    for base in (GPIO_OUT - 4, 0x20000000):  # GPIO direction + output, RAM
        bus.write32(base, 0x44332211)
        bus.write32(base + 4, 0x88776655)
        assert bus.read32(base + 2) == 0x66554433
        bus.write32(base + 2, 0xDDCCBBAA)
        assert bus.read32(base) == 0xBBAA2211
        assert bus.read32(base + 4) == 0x8877DDCC


def test_dump_prints_bytes(bus):
    bus.write32(GPIO_OUT, 0x12345678)
    assert bus.dump(GPIO_OUT, 4) == "40010004: 78 56 34 12"


def test_byte_store_to_uart_does_not_consume_received_data():
    """A byte write must not read the register: reading the UART pops its FIFO."""
    vm = VirtualMachine(ram_mb=1)
    uart = vm.peripherals["uart0"]
    uart.inject_input("r")
    vm.bus.write8(UART_DR, ord("A"))
    assert uart.get_output() == "A"
    assert vm.bus.read8(UART_DR) == ord("r")


def test_replacing_a_peripheral_forgets_the_old_register(bus):
    vm = VirtualMachine(ram_mb=1)
    vm.bus.write32(GPIO_OUT, 0x12345678)
    vm.add_peripheral("gpio0", type(vm.peripherals["gpio0"])("gpio0", 0x40010000))
    vm.bus.write8(GPIO_OUT, 0x01)
    assert vm.bus.read32(GPIO_OUT) == 0x01
