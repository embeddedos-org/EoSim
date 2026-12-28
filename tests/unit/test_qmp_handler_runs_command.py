# SPDX-License-Identifier: MIT
"""An event handler may run a QMP command, e.g. resume the VM when it stops."""

import json
import socket
import threading

import pytest

from eosim.engine.qemu.qmp_client import QMPClient

STOP = {"event": "STOP", "data": {}}


@pytest.fixture
def client():
    """The peer announces a STOP event before it answers "stop", as QEMU does."""
    ours, peer = socket.socketpair()
    ours.settimeout(2)

    def serve():
        with peer, peer.makefile("rb") as commands:
            for raw in commands:
                command = json.loads(raw)["execute"]
                messages = [STOP] if command == "stop" else []
                messages.append({"return": {"did": command}})
                peer.sendall(b"".join(json.dumps(m).encode() + b"\r\n" for m in messages))

    threading.Thread(target=serve, daemon=True).start()
    qmp = QMPClient()
    qmp._sock, qmp._connected = ours, True
    yield qmp
    qmp.disconnect()


def call(function):
    """Run ``function`` in a thread, so that a deadlock fails instead of hanging."""
    results = []
    thread = threading.Thread(target=lambda: results.append(function()), daemon=True)
    thread.start()
    thread.join(timeout=5)
    assert not thread.is_alive(), "deadlock"
    return results[0]


def test_handler_can_execute_a_command(client):
    replies = []
    client.on_event("STOP", lambda event: replies.append(client.cont()))
    assert call(client.stop) == {"return": {"did": "stop"}}
    assert replies == [{"return": {"did": "cont"}}]


def test_events_are_dispatched_before_execute_returns(client):
    seen = []
    client.on_event("STOP", seen.append)
    call(client.stop)
    assert seen == [STOP]


def test_events_are_dispatched_when_the_reply_never_comes(client):
    seen = []
    client.on_event("STOP", seen.append)
    client.disconnect()
    ours, peer = socket.socketpair()
    with peer:
        ours.settimeout(0.05)
        client._sock = ours
        peer.sendall(json.dumps(STOP).encode() + b"\r\n")
        with pytest.raises(socket.timeout):
            client.stop()
    assert seen == [STOP]
