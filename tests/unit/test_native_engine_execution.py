# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Execution and reporting contract for the native engine.

Two things are pinned here.

**The CPU really executes.** eosim/engine/native/cpu implements a small ARM32
subset (MOV imm, B, LDR, STR, BX LR, SVC, UDF). These tests hand-assemble
instructions, run them, and assert the resulting register and memory state, so
"there is a CPU" becomes a measured claim rather than an assumption.

**A run reports what happened.** VirtualMachine.run() used to return the literal
``success: True`` and print "EoS booted successfully" unconditionally, and
``eosim run <platform>`` never loaded any firmware. Stepping over zeroed memory
10000 times therefore printed "PASSED (10000 cycles)" and reported a successful
EoS boot with no EoS involved. These tests fix that behaviour in place:

  no firmware   -> success False, reason 'no-firmware', 0 cycles
  UDF reached   -> success True,  reason 'halted'
  runaway code  -> success False, reason 'cycle-limit'
"""
import struct

from eosim.engine.native import VirtualMachine

FLASH = 0x08000000


def arm(*words: int) -> bytes:
    """Little-endian ARM word stream."""
    return b"".join(struct.pack("<I", w) for w in words)


def mov_imm(rd: int, imm8: int) -> int:
    """MOV Rd, #imm8 — ARM data-processing, no rotate."""
    assert 0 <= rd <= 15 and 0 <= imm8 <= 0xFF
    return 0xE3A00000 | (rd << 12) | imm8


NOP = 0x00000000
UDF = 0xE7FFDEFE          # permanently undefined — used here as halt
BX_LR = 0xE12FFF1E


def _vm(prog: bytes) -> VirtualMachine:
    vm = VirtualMachine(name="test-vm", arch="arm", ram_mb=1)
    vm.load_binary(prog, addr=FLASH)
    return vm


class TestExecution:
    def test_mov_immediate_reaches_the_register(self):
        vm = _vm(arm(mov_imm(0, 0x2A), mov_imm(1, 0x07), UDF))
        r = vm.run(max_cycles=64, timeout_s=5)

        assert vm.cpu.state.regs[0] == 0x2A
        assert vm.cpu.state.regs[1] == 0x07
        assert r["cycles"] == 3   # 2 MOVs + the UDF that halts

    def test_udf_halts_and_is_the_only_success(self):
        vm = _vm(arm(mov_imm(0, 1), UDF))
        r = vm.run(max_cycles=64, timeout_s=5)

        assert vm.cpu.state.halted is True
        assert r["reason"] == "halted"
        assert r["success"] is True

    def test_running_off_the_end_is_not_success(self):
        """No halt instruction: the engine stops it, so it did not succeed."""
        vm = _vm(arm(*([NOP] * 8)))
        r = vm.run(max_cycles=16, timeout_s=5)

        assert r["reason"] == "cycle-limit"
        assert r["success"] is False
        assert r["cycles"] == 16

    def test_cycle_count_matches_instructions_retired(self):
        vm = _vm(arm(mov_imm(0, 1), mov_imm(0, 2), mov_imm(0, 3), UDF))
        r = vm.run(max_cycles=64, timeout_s=5)

        assert r["cycles"] == 4   # 3 MOVs + the UDF that halts
        assert vm.cpu.state.regs[0] == 3      # last write wins


def b(from_addr: int, to_addr: int) -> int:
    """B <to_addr> placed at from_addr. ARM: target = address of the B + 8 + imm24 * 4."""
    imm24 = ((to_addr - (from_addr + 8)) >> 2) & 0x00FFFFFF
    return 0xEA000000 | imm24


class TestBranch:
    def test_forward_branch_lands_on_its_target(self):
        """B at 0 to 8 skips the MOV at 4."""
        vm = _vm(arm(b(0, 8), mov_imm(0, 1), UDF))
        r = vm.run(max_cycles=64, timeout_s=5)

        assert vm.cpu.state.regs[0] == 0  # the skipped MOV did not run
        assert r["reason"] == "halted"
        assert r["cycles"] == 2  # B + UDF

    def test_backward_branch_lands_on_its_target(self):
        """0: B 8 / 4: UDF / 8: MOV r1,#7 / 12: B 4."""
        vm = _vm(arm(b(0, 8), UDF, mov_imm(1, 7), b(12, 4)))
        r = vm.run(max_cycles=64, timeout_s=5)

        assert vm.cpu.state.regs[1] == 7
        assert r["reason"] == "halted"
        assert r["cycles"] == 4  # B, MOV, B, UDF
        assert vm.cpu.state.pc == FLASH + 8  # one past the UDF at 4

    def test_branch_to_itself_stays_put(self):
        """B . (0xEAFFFFFE) is the usual idle loop."""
        vm = _vm(arm(NOP, b(4, 4)))
        assert b(4, 4) == 0xEAFFFFFE
        r = vm.run(max_cycles=10, timeout_s=5)

        assert r["reason"] == "cycle-limit"
        assert vm.cpu.state.pc == FLASH + 4

    def test_branch_to_address_zero_stays_in_32_bits(self):
        """0: NOP / 4: UDF / 8: B 0, entered at 8: B, NOP, UDF."""
        vm = VirtualMachine(name="test-vm", arch="arm", ram_mb=1)
        vm.load_binary(arm(NOP, UDF, b(8, 0)), addr=0)
        vm.cpu.state.pc = 8
        r = vm.run(max_cycles=10, timeout_s=5)

        assert r["reason"] == "halted"
        assert r["cycles"] == 3  # B, NOP, UDF
        assert vm.cpu.state.pc == 8  # one past the UDF at 4


class TestReportingContract:
    def test_no_firmware_is_a_failure_not_a_boot(self):
        """The regression this suite exists for."""
        vm = VirtualMachine(name="empty", arch="arm", ram_mb=1)
        r = vm.run(max_cycles=10000, timeout_s=5)

        assert r["success"] is False
        assert r["reason"] == "no-firmware"
        assert r["cycles"] == 0
        assert "No firmware loaded" in r["boot_log"]
        assert "booted successfully" not in r["boot_log"]

    def test_load_binary_marks_firmware_present(self):
        vm = VirtualMachine(name="v", arch="arm", ram_mb=1)
        assert vm.firmware_loaded is False
        vm.load_binary(arm(UDF), addr=FLASH)
        assert vm.firmware_loaded is True

    def test_load_firmware_from_file(self, tmp_path):
        img = tmp_path / "fw.bin"
        img.write_bytes(arm(mov_imm(2, 0x5A), UDF))

        vm = VirtualMachine(name="v", arch="arm", ram_mb=1)
        assert vm.load_firmware(str(img)) is True
        assert vm.firmware_path == str(img)

        r = vm.run(max_cycles=64, timeout_s=5)
        assert r["success"] is True
        assert vm.cpu.state.regs[2] == 0x5A

    def test_load_firmware_into_flash_mb_region(self, tmp_path):
        """With flash_mb the VM already maps a blank flash at 0x08000000.
        The image used to go into a second region at the same base, which
        sorted after the blank one, so the CPU fetched zeros (NOPs)."""
        img = tmp_path / "fw.bin"
        img.write_bytes(arm(mov_imm(2, 0x5A), UDF))

        vm = VirtualMachine(name="v", arch="arm", ram_mb=1, flash_mb=1)
        assert vm.load_firmware(str(img)) is True
        assert vm.bus.read32(FLASH) == mov_imm(2, 0x5A)

        r = vm.run(max_cycles=64, timeout_s=5)
        assert r["success"] is True
        assert r["reason"] == "halted"
        assert vm.cpu.state.regs[2] == 0x5A

    def test_load_binary_into_flash_mb_region(self):
        vm = VirtualMachine(name="v", arch="arm", ram_mb=1, flash_mb=1)
        vm.load_binary(arm(mov_imm(3, 0x11), UDF), addr=FLASH + 0x100)

        r = vm.run(max_cycles=64, timeout_s=5)
        assert r["reason"] == "halted"
        assert vm.cpu.state.regs[3] == 0x11
        # Still the one 1 MB flash region; the rest of it stays blank.
        assert [region.name for region in vm.bus.regions] == ["flash", "ram"]
        assert vm.bus.read32(FLASH) == 0

    def test_load_binary_into_ram(self):
        ram = 0x20000000
        vm = VirtualMachine(name="v", arch="arm", ram_mb=1)
        vm.load_binary(arm(mov_imm(4, 0x22), UDF), addr=ram + 0x100)

        r = vm.run(max_cycles=64, timeout_s=5)
        assert r["reason"] == "halted"
        assert vm.cpu.state.regs[4] == 0x22

    def test_second_image_replaces_the_first(self):
        vm = _vm(arm(mov_imm(0, 0x01), UDF))
        vm.run(max_cycles=64, timeout_s=5)
        assert vm.cpu.state.regs[0] == 0x01

        # Same address, one word longer than the first image.
        vm.load_binary(arm(mov_imm(0, 0x02), mov_imm(1, 0x03), UDF), addr=FLASH)
        r = vm.run(max_cycles=64, timeout_s=5)
        assert r["reason"] == "halted"
        assert vm.cpu.state.regs[0] == 0x02
        assert vm.cpu.state.regs[1] == 0x03
        assert [region.name for region in vm.bus.regions] == ["binary", "ram"]

    def test_missing_firmware_file_is_rejected(self):
        vm = VirtualMachine(name="v", arch="arm", ram_mb=1)
        assert vm.load_firmware("/nonexistent/fw.bin") is False
        assert vm.firmware_loaded is False

    def test_boot_log_has_real_newlines(self):
        """The log was written with escaped \\\\n, so it arrived as literal
        backslash-n and every consumer saw one long line."""
        vm = _vm(arm(UDF))
        r = vm.run(max_cycles=8, timeout_s=5)

        assert "\\n" not in r["boot_log"]
        assert "\n" in r["boot_log"]

    def test_dump_state_has_real_newlines(self):
        vm = _vm(arm(UDF))
        vm.run(max_cycles=8, timeout_s=5)
        assert "\\n" not in vm.dump_state()


class TestUndefinedInstructions:
    """The decoder covers a small ARM32 subset.

    An opcode outside it used to fall through the if/elif chain and be treated
    as a no-op. A real firmware image would therefore "run", compute nothing,
    and could still reach a halt and be reported as a successful boot. Since
    only a handful of instructions are decoded, that is the common case.
    """

    ADD_R0_R1_R2 = 0xE0810002      # not decoded
    PUSH_LR = 0xE52DE004           # not decoded

    def test_undefined_opcode_stops_the_run(self):
        vm = _vm(arm(mov_imm(1, 5), self.ADD_R0_R1_R2, UDF))
        r = vm.run(max_cycles=64, timeout_s=5)

        assert r["reason"] == "undefined-instruction"
        assert r["success"] is False
        assert r["undefined_count"] == 1

    def test_undefined_opcode_is_not_silently_skipped(self):
        """ADD r0,r1,r2 with r1=5, r2=3 must not leave r0 untouched and continue."""
        vm = _vm(arm(mov_imm(1, 5), mov_imm(2, 3), self.ADD_R0_R1_R2, UDF))
        r = vm.run(max_cycles=64, timeout_s=5)

        assert vm.cpu.state.regs[0] == 0          # it did not execute
        assert r["success"] is False              # and that is reported
        assert vm.cpu.last_undefined[1] == self.ADD_R0_R1_R2

    def test_prologue_of_a_real_function_is_rejected(self):
        """PUSH {lr} opens almost every compiled ARM function."""
        vm = _vm(arm(self.PUSH_LR, UDF))
        r = vm.run(max_cycles=64, timeout_s=5)

        assert r["reason"] == "undefined-instruction"
        assert "cannot execute a full firmware image" in r["boot_log"]

    def test_strict_mode_can_be_disabled(self):
        """Opt out for tracing experiments, but never by default."""
        vm = _vm(arm(mov_imm(1, 5), self.ADD_R0_R1_R2, UDF))
        vm.cpu.strict_undefined = False
        r = vm.run(max_cycles=64, timeout_s=5)

        assert r["reason"] == "halted"
        assert r["undefined_count"] == 1          # still counted, just not fatal


class TestTimeout:
    def test_timeout_is_reported_as_such(self):
        vm = _vm(arm(*([NOP] * 4)))
        r = vm.run(max_cycles=10_000_000, timeout_s=0.05)

        assert r["reason"] in ("timeout", "cycle-limit")
        assert r["success"] is False


class TestInstructionCap:
    """The CPU's own max_instructions cap is a budget, not a halt.

    CPUSimulator.step() halts the core when state.cycles reaches
    max_instructions (1,000,000 by default). VirtualMachine.run() reported any
    halt without an undefined opcode as reason 'halted', success True, so a
    program looping forever "succeeded" once it hit the cap: in one run of
    max_cycles >= 1,000,000, or in the 11th 100,000-cycle run on the same VM.
    """

    BRANCH_TO_SELF = 0xEAFFFFFE   # B . — never halts on its own

    def test_runaway_loop_stopped_by_the_cap_is_not_success(self):
        vm = _vm(arm(self.BRANCH_TO_SELF))
        vm.cpu.max_instructions = 50
        r = vm.run(max_cycles=1000, timeout_s=5)

        assert r["cycles"] == 50
        assert r["reason"] == "cycle-limit"
        assert r["success"] is False

    def test_later_run_on_a_capped_cpu_is_not_success(self):
        vm = _vm(arm(self.BRANCH_TO_SELF))
        vm.cpu.max_instructions = 50
        vm.run(max_cycles=40, timeout_s=5)          # under the cap
        r2 = vm.run(max_cycles=40, timeout_s=5)     # crosses it
        r3 = vm.run(max_cycles=40, timeout_s=5)     # core already capped

        assert (r2["reason"], r2["success"]) == ("cycle-limit", False)
        assert (r3["reason"], r3["success"]) == ("cycle-limit", False)

    def test_udf_on_the_last_allowed_instruction_is_still_a_halt(self):
        vm = _vm(arm(mov_imm(0, 1), UDF))
        vm.cpu.max_instructions = 2                 # UDF retires as instruction 2
        r = vm.run(max_cycles=1000, timeout_s=5)

        assert (r["reason"], r["success"]) == ("halted", True)
        assert vm.cpu.instruction_limit_reached is False

    def test_reset_clears_the_cap_flag(self):
        vm = _vm(arm(self.BRANCH_TO_SELF))
        vm.cpu.max_instructions = 10
        vm.run(max_cycles=100, timeout_s=5)
        assert vm.cpu.instruction_limit_reached is True

        vm.load_binary(arm(UDF), addr=FLASH)        # resets the CPU
        r = vm.run(max_cycles=100, timeout_s=5)
        assert vm.cpu.instruction_limit_reached is False
        assert (r["reason"], r["success"]) == ("halted", True)
