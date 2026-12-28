# SPDX-License-Identifier: MIT
"""A second run() on a halted CPU executes nothing and must not claim success."""

import struct

import pytest

from eosim.engine.native import VirtualMachine

MOV_R0_1, UDF, UNDECODED, NOP = 0xE3A00001, 0xE7FFDEFE, 0xE0800001, 0


def vm_with(*words):
    vm = VirtualMachine(arch="arm", ram_mb=1)
    vm.load_binary(struct.pack(f"<{len(words)}I", *words))
    return vm


@pytest.mark.parametrize(
    "words, first_reason", [((MOV_R0_1, UDF), "halted"), ((UNDECODED,), "undefined-instruction")]
)
def test_rerun_is_not_a_success(words, first_reason):
    vm = vm_with(*words)
    assert vm.run()["reason"] == first_reason
    second = vm.run()
    assert (second["success"], second["reason"], second["cycles"]) == (False, "already-halted", 0)
    assert "already halted" in second["boot_log"]
    assert vm.running is False


def test_reloading_the_image_runs_it_again():
    vm = vm_with(MOV_R0_1, UDF)
    first = vm.run()
    vm.load_binary(struct.pack("<2I", MOV_R0_1, UDF))
    second = vm.run()
    assert (second["success"], second["cycles"]) == (True, first["cycles"])


def test_a_run_stopped_by_its_cycle_budget_can_continue():
    vm = vm_with(NOP, NOP, NOP, UDF)
    assert vm.run(max_cycles=2)["reason"] == "cycle-limit"
    assert vm.run()["reason"] == "halted"
