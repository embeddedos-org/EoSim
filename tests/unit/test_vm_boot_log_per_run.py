# SPDX-License-Identifier: MIT
"""run()["boot_log"] holds the output of that run only."""

import struct

from eosim.engine.native import VirtualMachine

UDF, UNDECODED = 0xE7FFDEFE, 0xE0800001


def image(word):
    return struct.pack("<I", word)


def test_boot_log_does_not_repeat_the_previous_run():
    vm = VirtualMachine(arch="arm", ram_mb=1)
    vm.load_binary(image(UDF))
    assert "stopped (halted)" in vm.run()["boot_log"]
    vm.load_binary(image(UNDECODED))
    second = vm.run()["boot_log"]
    assert second.count("EoSim Virtual Machine:") == 1
    assert "stopped (halted)" not in second
    assert "stopped (undefined-instruction)" in second


def test_a_run_without_firmware_has_its_own_log_too():
    vm = VirtualMachine(arch="arm", ram_mb=1)
    logs = [vm.run()["boot_log"] for _ in range(2)]
    assert logs[0] == logs[1]


def test_the_uart_keeps_the_whole_history():
    vm = VirtualMachine(arch="arm", ram_mb=1)
    first, second = vm.run()["boot_log"], vm.run()["boot_log"]
    assert vm.get_uart_output() == first + second
