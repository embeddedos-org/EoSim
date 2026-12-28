# SPDX-License-Identifier: MIT
"""cpsr in the two "g" reply layouts an ARM stub can send."""

import socket

import pytest

from eosim.engine.qemu.gdb_client import GDBRemoteClient

CORE = [0x1000 + i for i in range(16)]
CPSR = 0x600001D3
FPA = "ff" * (8 * 12 + 4)  # f0-f7 (12 bytes each) and fps


def words(*values):
    return "".join(v.to_bytes(4, "little").hex() for v in values)


@pytest.mark.parametrize(
    "reply",
    [words(*CORE, CPSR), words(*CORE) + FPA + words(CPSR)],
    ids=["arm-core.xml layout", "original layout with FPA registers"],
)
def test_all_registers(reply):
    ours, stub = socket.socketpair()
    with ours, stub:
        client = GDBRemoteClient(arch="arm")
        client._sock, client._no_ack_mode = ours, True
        ours.settimeout(2)
        stub.sendall(f"${reply}#{sum(reply.encode()) & 0xFF:02x}".encode())
        regs = client.read_all_registers()
    assert [regs[f"r{i}"] for i in range(16)] == CORE
    assert regs["cpsr"] == CPSR
