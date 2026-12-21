# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""An image that starts inside RAM or flash and runs past its end reads back whole (#271)."""

from eosim.engine.native import VirtualMachine

RAM = 0x20000000
FLASH = 0x08000000
MB = 1024 * 1024


def _readback(vm, addr, n):
    return bytes(vm.bus.read8(addr + i) for i in range(n))


def test_image_running_past_ram_end_reads_back():
    vm = VirtualMachine(ram_mb=1)
    addr = RAM + MB - 8
    img = bytes(range(1, 17))  # 8 bytes inside RAM, 8 past its end
    vm.load_binary(img, addr)
    assert _readback(vm, addr, 16) == img


def test_image_running_past_flash_end_reads_back(tmp_path):
    vm = VirtualMachine(ram_mb=1, flash_mb=1)
    addr = FLASH + MB - 4
    img = bytes(range(0x21, 0x29))  # 4 bytes inside flash, 4 past its end
    fw = tmp_path / "fw.bin"
    fw.write_bytes(img)
    assert vm.load_firmware(str(fw), addr)
    assert _readback(vm, addr, 8) == img


def test_reloading_over_a_partial_image_replaces_both_parts():
    vm = VirtualMachine(ram_mb=1)
    addr = RAM + MB - 8
    vm.load_binary(bytes(range(1, 17)), addr)
    second = bytes(range(0x81, 0x91))
    vm.load_binary(second, addr)
    assert _readback(vm, addr, 16) == second
    assert [r.name for r in vm.bus.regions].count("binary") == 1


def test_image_inside_ram_unchanged():
    """Guard: an image wholly inside RAM was already written into it (passes before the fix too)."""
    vm = VirtualMachine(ram_mb=1)
    img = bytes(range(1, 17))
    vm.load_binary(img, RAM + 0x100)
    assert _readback(vm, RAM + 0x100, 16) == img
    assert [r.name for r in vm.bus.regions] == ["ram"]
