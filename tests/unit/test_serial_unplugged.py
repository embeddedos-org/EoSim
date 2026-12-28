# SPDX-License-Identifier: MIT
"""An unplugged serial adapter must be noticed."""

import logging

import pytest

from eosim.integrations.serial_bridge import SerialBridge


class Port:
    """A port that delivers `data` and then fails, as one that is unplugged does."""

    def __init__(self, data=b""):
        self.is_open = True
        self._data = data

    @property
    def in_waiting(self):
        if not self._data:
            raise OSError(6, "Device not configured")
        return len(self._data)

    def read(self, size):
        out, self._data = self._data[:size], self._data[size:]
        return out

    def close(self):
        self.is_open = False


@pytest.fixture
def bridge():
    b = SerialBridge()
    yield b
    b.disconnect()


def test_a_lost_port_ends_the_reader_and_is_reported(bridge, caplog):
    received = []
    bridge._port, bridge._port_name = Port(b"boot ok\n"), "/dev/ttyACM0"
    bridge.set_on_receive(received.append)
    with caplog.at_level(logging.WARNING):
        bridge.start_reading()
        reader = bridge._read_thread
        reader.join(timeout=1.0)
    assert not reader.is_alive()
    assert received == ["boot ok\n"]
    assert bridge.is_connected is False
    assert "/dev/ttyACM0" in caplog.text and "Device not configured" in caplog.text


def test_reading_works_again_on_a_new_port(bridge):
    bridge._port = Port()
    bridge.start_reading()
    bridge._read_thread.join(timeout=1.0)
    received = []
    bridge.set_on_receive(received.append)
    bridge._port = Port(b"back\n")
    bridge.start_reading()
    bridge._read_thread.join(timeout=1.0)
    assert received == ["back\n"]


def test_an_oserror_in_the_callback_is_not_a_lost_port(bridge):
    calls = []

    def callback(text):
        calls.append(text)
        if len(calls) == 1:
            raise OSError("log file is full")
        bridge._running = False

    class TwoReads(Port):
        in_waiting = 1

    bridge._port = TwoReads(b"ab")
    bridge.set_on_receive(callback)
    bridge._running = True
    bridge._read_loop()
    assert calls == ["a", "b"]
    assert bridge.is_connected is True
