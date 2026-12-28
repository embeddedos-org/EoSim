# SPDX-License-Identifier: MIT
"""SerialBridge limits the length of a line, not of a read (#362)."""

import pytest

from eosim.integrations.serial_bridge import SerialBridge


def test_many_short_lines_in_one_read_all_arrive():
    text = "".join("boot log line %03d\n" % i for i in range(500))
    assert len(text) > 4096
    received = []
    bridge = SerialBridge()

    class Port:
        is_open = True
        in_waiting = len(text)

        def read(self, size):
            bridge._running = False
            return text.encode()[:size]

    bridge._port = Port()
    bridge.set_on_receive(received.append)
    bridge._running = True
    bridge._read_loop()
    assert "".join(received) == text


@pytest.mark.parametrize("end", ["\n", "\r\n", "\r"])
def test_only_the_overlong_line_is_cut(end):
    text = "first" + end + "x" * 5000 + end + "last" + end
    assert SerialBridge.sanitize_input(text) == "first" + end + "x" * 4096 + end + "last" + end


def test_a_line_of_exactly_the_limit_is_kept():
    assert SerialBridge.sanitize_input("x" * 4096 + "\n") == "x" * 4096 + "\n"
