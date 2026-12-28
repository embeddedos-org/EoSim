# SPDX-License-Identifier: MIT
"""The link register of an AArch64 target (x30) reaches CPUState.lr."""

from unittest.mock import MagicMock

from eosim.engine.native.cpu import CPUState
from eosim.engine.qemu.state_bridge import TargetStateBridge


def bridge_for(regs, state):
    gdb = MagicMock(connected=True, arch="aarch64")
    gdb.read_all_registers.return_value = regs
    bridge = TargetStateBridge(gdb)
    bridge.set_cpu_state(state)
    return bridge


def test_x30_is_shown_as_lr():
    state = CPUState(arch="arm64")
    bridge_for({"x30": 0x40080124, "sp": 0x7FF0, "pc": 0x40080200}, state).update_cpu_state()
    assert (state.pc, state.sp, state.lr) == (0x40080200, 0x7FF0, 0x40080124)
    assert "LR: 0x40080124" in state.dump()


def test_lr_is_kept_when_the_reply_has_no_x30():
    state = CPUState(arch="arm64", lr=0x1234)
    bridge_for({"x0": 1}, state).update_cpu_state()
    assert state.lr == 0x1234
