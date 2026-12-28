# SPDX-License-Identifier: MIT
"""The GDB client decodes registers with the layout of the target's arch."""

import socket
import time
from unittest.mock import MagicMock

import pytest

from eosim.core.platform import Platform, QemuConfig
from eosim.engine import backend
from eosim.engine.backend import QemuLiveEngine
from eosim.engine.native.cpu import CPUState
from eosim.engine.qemu.gdb_client import GDBError, GDBRemoteClient
from eosim.engine.qemu.state_bridge import TargetStateBridge


def rsp(payload: str) -> bytes:
    return f"${payload}#{sum(payload.encode()) & 0xFF:02x}".encode()


@pytest.fixture
def attach():
    """attach(arch) -> (client, the stub's end of the connection)."""
    opened = []

    def _attach(arch):
        ours, stub = socket.socketpair()
        ours.settimeout(2)
        opened.extend([ours, stub])
        client = GDBRemoteClient(arch=arch)
        client._sock, client._connected, client._no_ack_mode = ours, True, True
        return client, stub

    yield _attach
    for sock in opened:
        sock.close()


@pytest.mark.parametrize("arch, size", [("riscv32", 4), ("riscv64", 8)])
def test_riscv_registers_reach_the_cpu_state(attach, arch, size):
    """QEMU sends x0-x31 and pc for RISC-V (target/riscv/gdbstub.c)."""
    client, stub = attach(arch)
    values = [0x100 + i for i in range(32)] + [0x80000000]
    stub.sendall(rsp("".join(v.to_bytes(size, "little").hex() for v in values)))
    state = CPUState(arch=arch)
    bridge = TargetStateBridge(client)
    bridge.set_cpu_state(state)
    bridge.update_cpu_state()
    assert state.regs == values[:32]
    assert (state.pc, state.lr, state.sp) == (0x80000000, 0x101, 0x102)


def test_riscv64_register_write_is_eight_bytes(attach):
    client, stub = attach("riscv64")
    stub.sendall(rsp("OK"))
    client.write_register(5, 1)
    assert stub.recv(100) == rsp("P5=0100000000000000")


def test_an_arch_without_a_layout_is_refused_not_guessed(attach):
    client, stub = attach("x86_64")
    stub.sendall(rsp("00" * 164))
    assert client.register_names == []
    with pytest.raises(GDBError, match="No register layout for arch 'x86_64'"):
        client.read_all_registers()
    with pytest.raises(GDBError, match="No register layout for arch 'x86_64'"):
        client.write_register(0, 1)


@pytest.mark.parametrize(
    "platform_arch, gdb_arch",
    [("arm", "arm"), ("arm64", "aarch64"), ("aarch64", "aarch64"), ("riscv64", "riscv64")],
)
def test_qemu_live_uses_the_platform_arch(monkeypatch, platform_arch, gdb_arch):
    from eosim.engine.qemu import qmp_client

    process = MagicMock()
    process.poll.return_value = None
    monkeypatch.setattr(time, "sleep", lambda seconds: None)
    monkeypatch.setattr(backend.shutil, "which", lambda name: "/usr/bin/" + name)
    monkeypatch.setattr(backend.subprocess, "Popen", MagicMock(return_value=process))
    monkeypatch.setattr(qmp_client, "QMPClient", MagicMock())
    monkeypatch.setattr(GDBRemoteClient, "connect", lambda self, **kwargs: None)
    engine = QemuLiveEngine()
    engine.run(Platform(name="live", arch=platform_arch, qemu=QemuConfig()))
    assert engine.gdb.arch == gdb_arch
