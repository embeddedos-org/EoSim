# SPDX-License-Identifier: MIT
"""The state bridge polls registers while another thread uses the GDB client."""

import socket
import threading
import time

import pytest

from eosim.engine.qemu.gdb_client import GDBRemoteClient
from eosim.engine.qemu.state_bridge import TargetStateBridge

REGISTERS, MEMORY = "11" * 68, "deadbeef"


def serve(sock):
    """Answer "g" and "m" in the order they arrive, as a stub does."""
    replies = {b"g": REGISTERS, b"m": MEMORY}
    with sock, sock.makefile("rb") as stream:
        while stream.read(1):  # "$"
            command = stream.read(1)
            while stream.read(1) not in (b"#", b""):
                pass
            stream.read(2)
            reply = replies.get(command, "OK")
            sock.sendall(f"${reply}#{sum(reply.encode()) & 0xFF:02x}".encode())


@pytest.fixture
def client():
    ours, stub = socket.socketpair()
    ours.settimeout(2)
    threading.Thread(target=serve, args=(stub,), daemon=True).start()
    gdb = GDBRemoteClient(arch="arm")
    gdb._sock, gdb._connected, gdb._no_ack_mode = ours, True, True
    yield gdb
    gdb.disconnect()


def test_polling_does_not_mix_up_replies(client):
    bridge = TargetStateBridge(client, poll_interval=0)
    polled = []
    real_read = bridge.read_registers
    bridge.read_registers = lambda: polled.append(real_read()) or polled[-1]
    bridge.start_polling()
    deadline = time.monotonic() + 10
    reads = 0
    try:
        while reads < 500 or (len(polled) < 10 and time.monotonic() < deadline):
            reads += 1
            assert client.read_memory(0x20000000, 4) == bytes.fromhex(MEMORY)
    finally:
        bridge.stop_polling()
    assert len(polled) >= 10
    assert all(regs.get("cpsr") == 0x11111111 for regs in polled)
