# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests for #317: the documented /ws/simulations/{name} endpoint exists."""

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402
from starlette.websockets import WebSocketDisconnect  # noqa: E402

from eosim.api.server import EoSimAPIServer  # noqa: E402


class CountingSim:
    def __init__(self):
        self.ticks = 0

    def tick(self):
        self.ticks += 1

    def get_state(self):
        return {"ticks": self.ticks}


@pytest.fixture
def client():
    server = EoSimAPIServer()
    server.add_simulation("ecu1", CountingSim())
    return TestClient(server.create_app())


def test_tick_advances_and_every_message_returns_the_state(client):
    with client.websocket_connect("/ws/simulations/ecu1") as ws:
        ws.send_text("tick")
        assert ws.receive_json() == {"ticks": 1}
        ws.send_text("state")
        assert ws.receive_json() == {"ticks": 1}


def test_unknown_simulation_closes_with_a_reason(client):
    with client.websocket_connect("/ws/simulations/nope") as ws:
        with pytest.raises(WebSocketDisconnect) as closed:
            ws.receive_text()
    assert closed.value.code == 1008
    assert closed.value.reason == "Simulation not found"
