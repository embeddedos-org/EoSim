# SPDX-License-Identifier: MIT
"""Run-length encoded and escaped replies of a GDB stub are decoded."""

import socket

import pytest

from eosim.engine.qemu.gdb_client import GDBRemoteClient


def rsp(payload: str) -> bytes:
    return f"${payload}#{sum(payload.encode()) & 0xFF:02x}".encode()


@pytest.fixture
def link():
    ours, stub = socket.socketpair()
    ours.settimeout(2)
    client = GDBRemoteClient(arch="arm")
    client._sock, client._connected, client._no_ack_mode = ours, True, True
    yield client, stub
    ours.close()
    stub.close()


def test_run_length_encoded_memory(link):
    client, stub = link
    stub.sendall(rsp("0* "))  # the example in the GDB manual: "0000"
    assert client.read_memory(0x20000000, 2) == b"\x00\x00"


def test_run_length_encoded_registers(link):
    client, stub = link
    # r0 = 0x12, then 134 zero digits: 96 + 38, each a digit and its repeats.
    stub.sendall(rsp("12" + "0*" + chr(95 + 29) + "0*" + chr(37 + 29)))
    regs = client.read_all_registers()
    assert len(regs) == 17
    assert (regs["r0"], regs["r1"], regs["cpsr"]) == (0x12, 0, 0)


def test_escaped_characters_in_the_target_description(link):
    """QEMU escapes # $ * } in the XML; the next offset counts decoded bytes."""
    client, stub = link
    stub.sendall(rsp("m<!-- }\x03 }\x04 ") + rsp("l}\x0a }] -->"))
    assert client.get_target_description() == "<!-- # $ * } -->"
    assert rsp("qXfer:features:read:target.xml:9,ffff") in stub.recv(4096)


def test_plain_replies_are_unchanged(link):
    client, stub = link
    stub.sendall(rsp("T05thread:01;"))
    assert client.step() == "T05thread:01;"
