# SPDX-License-Identifier: MIT
"""GDB stubs may send ``O`` console-output packets before a stop reply."""

import logging
import socket

import pytest

from eosim.engine.qemu import gdb_client
from eosim.engine.qemu.gdb_client import GDBError, GDBRemoteClient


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


@pytest.mark.parametrize("method", ["continue_execution", "step", "halt"])
def test_console_output_is_not_the_stop_reason(link, method):
    client, stub = link
    stub.sendall(rsp("O68690a") + rsp("O") + rsp("T05thread:01;"))
    assert getattr(client, method)() == "T05thread:01;"


def test_the_next_command_gets_its_own_reply(link):
    client, stub = link
    stub.sendall(rsp("O6869") + rsp("S05") + rsp("01020304"))
    client.continue_execution()
    assert client.read_memory(0x20000000, 4) == b"\x01\x02\x03\x04"


def test_console_output_is_logged(link, caplog):
    client, stub = link
    stub.sendall(rsp("O68690a") + rsp("S05"))
    with caplog.at_level(logging.INFO, logger=gdb_client.__name__):
        client.continue_execution()
    assert "hi" in caplog.text


def test_malformed_console_output_does_not_end_the_wait(link):
    client, stub = link
    stub.sendall(rsp("Ozz") + rsp("S05"))
    assert client.continue_execution() == "S05"


def test_an_error_after_console_output_still_raises(link):
    client, stub = link
    stub.sendall(rsp("O6869") + rsp("E01"))
    with pytest.raises(GDBError, match="Continue failed: E01"):
        client.continue_execution()
