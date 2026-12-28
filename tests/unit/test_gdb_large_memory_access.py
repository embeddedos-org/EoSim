# SPDX-License-Identifier: MIT
"""Memory transfers larger than the stub's packet buffer."""

import random
import socket
import threading

import pytest

from eosim.engine.qemu.gdb_client import GDBError, GDBRemoteClient

BASE, LIMIT = 0x20000000, 4096  # QEMU: MAX_PACKET_LENGTH


class Stub:
    """RAM behind QEMU's limits: E22 for a long read, silence for a long write."""

    def __init__(self, sock, size, longest_reply=LIMIT):
        self.sock, self.longest_reply = sock, longest_reply
        self.ram = bytearray(size)

    def serve(self):
        with self.sock, self.sock.makefile("rb") as stream:
            while packet := self._packet(stream):
                reply = self._answer(packet)
                if reply is not None:
                    self.sock.sendall(f"${reply}#{sum(reply.encode()) & 0xFF:02x}".encode())

    @staticmethod
    def _packet(stream):
        data = b""
        while (c := stream.read(1)) and c != b"#":
            data += c
        stream.read(2)
        return data[1:].decode()

    def _answer(self, packet):
        if len(packet) >= LIMIT:
            return None
        if packet[0] not in "mM":
            return "OK"
        head, _, payload = packet[1:].partition(":")
        addr, length = (int(x, 16) for x in head.split(","))
        start = addr - BASE
        if start < 0 or start + length > len(self.ram):
            return "E14"
        if packet[0] == "M":
            self.ram[start : start + length] = bytes.fromhex(payload)
            return "OK"
        if length > LIMIT // 2:
            return "E22"
        return self.ram[start : start + min(length, self.longest_reply // 2)].hex()


@pytest.fixture
def connect():
    clients = []

    def _connect(size, **kwargs):
        ours, theirs = socket.socketpair()
        ours.settimeout(1)
        stub = Stub(theirs, size, **kwargs)
        threading.Thread(target=stub.serve, daemon=True).start()
        client = GDBRemoteClient(arch="arm")
        client._sock, client._connected, client._no_ack_mode = ours, True, True
        clients.append(client)
        return client, stub

    yield _connect
    for client in clients:
        client.disconnect()


@pytest.mark.parametrize("size", [1, 1024, 1025, 2049, 10_000])
def test_round_trip(connect, size):
    client, stub = connect(size)
    data = random.Random(size).randbytes(size)
    client.write_memory(BASE, data)
    assert stub.ram == data
    assert client.read_memory(BASE, size) == data


def test_a_stub_may_return_less_than_asked(connect):
    client, stub = connect(1000, longest_reply=256)
    stub.ram[:] = random.Random(1).randbytes(1000)
    assert client.read_memory(BASE, 1000) == stub.ram


def test_running_past_the_end_of_memory_is_an_error(connect):
    client, _ = connect(1500)
    with pytest.raises(GDBError, match="Memory read failed: E14"):
        client.read_memory(BASE, 3000)
    with pytest.raises(GDBError, match="Memory write failed: E14"):
        client.write_memory(BASE, bytes(3000))
