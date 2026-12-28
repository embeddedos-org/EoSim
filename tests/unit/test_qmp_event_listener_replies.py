# SPDX-License-Identifier: MIT
"""execute() gets every reply while the QMP event listener is running."""

import json
import socket
import threading

import pytest

from eosim.engine.qemu.qmp_client import QMPClient

CALLS = 300


def line(obj) -> bytes:
    return json.dumps(obj).encode() + b"\r\n"


@pytest.fixture
def client():
    """A client whose peer sends an event before and after every reply."""
    ours, peer = socket.socketpair()
    ours.settimeout(2)

    def serve():
        with peer, peer.makefile("rb") as commands:
            for n, raw in enumerate(commands):
                reply = {"return": {"n": n, "cmd": json.loads(raw)["execute"]}}
                tick = line({"event": "TICK", "data": {}})
                try:
                    peer.sendall(tick + line(reply) + tick)
                except OSError:
                    return

    server = threading.Thread(target=serve, daemon=True)
    server.start()
    qmp = QMPClient()
    qmp._sock, qmp._connected = ours, True
    yield qmp
    qmp.disconnect()
    server.join(timeout=5)


def test_no_reply_is_lost_to_the_listener(client):
    client.start_event_listener()
    for n in range(CALLS):
        assert client.query_status() == {"n": n, "cmd": "query-status"}


def test_every_event_is_still_dispatched(client):
    seen, all_seen = [], threading.Event()

    def on_tick(event):
        seen.append(event)
        if len(seen) == 2 * CALLS:
            all_seen.set()

    client.on_event("TICK", on_tick)
    client.start_event_listener()
    for _ in range(CALLS):
        client.query_status()
    assert all_seen.wait(timeout=5), f"{len(seen)} of {2 * CALLS} events"


def test_listener_handler_can_run_a_command(client):
    asked, replies, done = [], [], threading.Event()

    def on_tick(event):
        if threading.current_thread() is client._event_thread and not asked:
            asked.append(event)
            replies.append(client.query_status())
            done.set()

    client.on_event("TICK", on_tick)
    client.start_event_listener()
    client.query_status()
    assert done.wait(timeout=5)
    assert replies[0]["cmd"] == "query-status"
