# SPDX-License-Identifier: MIT
"""A live QEMU session is a success only if something can control it.

The QMP and GDB clients are the real ones; only their connect call is replaced.
"""

import time
from unittest.mock import MagicMock

import pytest

from eosim.core.platform import Platform, QemuConfig
from eosim.engine import backend
from eosim.engine.backend import QemuLiveEngine
from eosim.engine.qemu.gdb_client import GDBRemoteClient
from eosim.engine.qemu.qmp_client import QMPClient


@pytest.fixture
def session(monkeypatch):
    """session(qmp=bool, gdb=bool) -> (engine, process, result)."""

    def connect(works):
        def _connect(client, *args, **kwargs):
            if not works:
                raise ConnectionRefusedError("refused")
            client._connected = True

        return _connect

    def _session(qmp, gdb):
        process = MagicMock()
        process.poll.return_value = None
        monkeypatch.setattr(time, "sleep", lambda seconds: None)
        monkeypatch.setattr(backend.shutil, "which", lambda name: "/usr/bin/" + name)
        monkeypatch.setattr(backend.subprocess, "Popen", MagicMock(return_value=process))
        monkeypatch.setattr(QMPClient, "connect_tcp", connect(qmp))
        monkeypatch.setattr(GDBRemoteClient, "connect", connect(gdb))
        engine = QemuLiveEngine()
        return engine, process, engine.run(Platform(name="live", arch="arm", qemu=QemuConfig()))

    return _session


def test_no_connection_is_a_failure_and_ends_qemu(session):
    engine, process, res = session(qmp=False, gdb=False)
    assert (res.success, res.stdout) == (False, "")
    assert "QMP connection failed: refused" in res.stderr
    assert "GDB connection failed: refused" in res.stderr
    process.terminate.assert_called_once()


@pytest.mark.parametrize("qmp, gdb", [(True, True), (True, False), (False, True)])
def test_one_connection_is_enough(session, qmp, gdb):
    engine, process, res = session(qmp=qmp, gdb=gdb)
    assert res.success is True
    assert res.stdout.startswith("QEMU live session started")
    assert ("QMP connection failed" in res.stderr) is not qmp
    assert ("GDB connection failed" in res.stderr) is not gdb
    process.terminate.assert_not_called()
