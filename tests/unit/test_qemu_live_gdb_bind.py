# SPDX-License-Identifier: MIT
"""The unauthenticated control ports of a live QEMU session stay on localhost."""

from unittest.mock import MagicMock

import pytest

from eosim.core.platform import Platform, QemuConfig
from eosim.engine import backend
from eosim.engine.backend import QemuLiveEngine


@pytest.mark.parametrize("option, port", [("-gdb", 45231), ("-qmp", 45232)])
def test_control_port_is_bound_to_localhost(monkeypatch, option, port):
    monkeypatch.setattr(backend.shutil, "which", lambda name: "/usr/bin/" + name)
    popen = MagicMock(side_effect=OSError("not launched in this test"))
    monkeypatch.setattr(backend.subprocess, "Popen", popen)
    plat = Platform(name="live", arch="arm", qemu=QemuConfig(gdb_port=45231, qmp_port=45232))
    QemuLiveEngine().run(plat)
    cmd = popen.call_args.args[0]
    kind, host, rest = cmd[cmd.index(option) + 1].split(":", 2)
    assert kind == "tcp"
    assert host in ("localhost", "127.0.0.1"), "listens on %r" % (host or "all interfaces")
    assert rest.split(",")[0] == str(port)
