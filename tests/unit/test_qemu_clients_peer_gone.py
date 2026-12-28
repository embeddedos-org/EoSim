# SPDX-License-Identifier: MIT
"""``connected`` turns False when QEMU (or OpenOCD) goes away."""

import socket

import pytest

from eosim.engine.qemu.gdb_client import GDBError, GDBRemoteClient
from eosim.engine.qemu.qmp_client import QMPClient, QMPError
from eosim.engine.qemu.state_bridge import TargetStateBridge


def attach(client):
    ours, peer = socket.socketpair()
    ours.settimeout(2)
    client._sock, client._connected = ours, True
    return client, peer


@pytest.fixture(params=["gdb", "qmp"])
def link(request):
    if request.param == "gdb":
        client, peer = attach(GDBRemoteClient())
        command = client.read_all_registers
    else:
        client, peer = attach(QMPClient())
        command = client.query_status
    yield client, peer, command
    client.disconnect()
    peer.close()


def test_connected_is_false_after_the_peer_closed(link):
    client, peer, command = link
    assert client.connected is True
    peer.close()
    with pytest.raises((GDBError, QMPError, ConnectionError)):
        command()
    assert client.connected is False


def test_a_reset_counts_as_closed(link):
    client, _, command = link

    class ResetSocket:
        def sendall(self, data):
            pass

        def recv(self, size):
            raise ConnectionResetError("reset by peer")

    real, client._sock = client._sock, ResetSocket()
    with pytest.raises(ConnectionResetError):
        command()
    client._sock = real
    assert client.connected is False


def test_a_timeout_does_not_mean_disconnected(link):
    client, _, command = link
    client._sock.settimeout(0.05)
    with pytest.raises(socket.timeout):
        command()
    assert client.connected is True


def test_the_state_bridge_stops_asking_a_dead_target():
    client, peer = attach(GDBRemoteClient())
    peer.close()
    bridge = TargetStateBridge(client)
    assert bridge.read_registers() == {}
    assert client.connected is False
    client.disconnect()
