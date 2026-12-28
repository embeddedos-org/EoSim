# SPDX-License-Identifier: MIT
"""XPlaneEngine.available() must notice that nothing listens on the port.

Real loopback sockets, with the port redirected so that a running X-Plane does
not matter.
"""

import socket

import pytest

from eosim.engine.backend import XPlaneEngine

real_socket = socket.socket


@pytest.fixture
def udp_port(monkeypatch):
    """A bound UDP socket that takes the place of X-Plane's port 49000."""
    server = real_socket(socket.AF_INET, socket.SOCK_DGRAM)
    server.bind(("127.0.0.1", 0))
    port = server.getsockname()[1]

    class Redirected(real_socket):
        def connect(self, address):
            assert address == ("127.0.0.1", 49000)
            super().connect(("127.0.0.1", port))

    monkeypatch.setattr(socket, "socket", Redirected)
    yield server
    server.close()


def test_available_when_something_listens(udp_port):
    assert XPlaneEngine.available() is True


def test_not_available_when_nothing_listens(udp_port):
    udp_port.close()
    assert XPlaneEngine.available() is False
