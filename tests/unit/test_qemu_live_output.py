# SPDX-License-Identifier: MIT
"""What a live QEMU session does with the output of the QEMU process.

A small Python script stands in for QEMU, so the process and its output
handles are real; the QMP and GDB clients are replaced.
"""

import subprocess
import sys
import time
from unittest.mock import MagicMock

import pytest

from eosim.core.platform import Platform, QemuConfig
from eosim.engine import backend
from eosim.engine.backend import QemuLiveEngine
from eosim.engine.qemu import gdb_client, qmp_client

real_popen, real_sleep = subprocess.Popen, time.sleep


@pytest.fixture
def start(tmp_path, monkeypatch):
    """start(script, until, **run_args) -> (engine, result)."""
    engine = QemuLiveEngine()

    def _start(script, until, **run_args):
        def launch(cmd, **kwargs):
            return real_popen([sys.executable, "-c", script, str(tmp_path / "mark")], **kwargs)

        def wait_for_the_process(_seconds):
            deadline = time.monotonic() + 10
            while not until(engine._process) and time.monotonic() < deadline:
                real_sleep(0.02)

        monkeypatch.setattr(backend.shutil, "which", lambda name: "/usr/bin/" + name)
        monkeypatch.setattr(backend.subprocess, "Popen", launch)
        monkeypatch.setattr(time, "sleep", wait_for_the_process)
        monkeypatch.setattr(qmp_client, "QMPClient", MagicMock())
        monkeypatch.setattr(gdb_client, "GDBRemoteClient", MagicMock())
        plat = Platform(name="live", arch="arm", qemu=QemuConfig(extra_args=[]))
        return engine, engine.run(plat, **run_args)

    yield _start
    engine.stop()


CHATTY = """
import pathlib, sys, time
for _ in range(64):
    sys.stdout.write("x" * 4096)
    sys.stderr.write("y" * 4096)
print("console end", flush=True)
pathlib.Path(sys.argv[1]).write_text("done")
time.sleep(30)
"""

REFUSES = """
import sys
sys.stderr.write("qemu-system-arm: -machine nosuch: unsupported machine type\\n")
sys.exit(3)
"""


def test_a_guest_that_prints_a_lot_is_not_blocked(start, tmp_path):
    mark = tmp_path / "mark"
    _, res = start(CHATTY, until=lambda proc: mark.exists())
    assert mark.exists(), "still blocked writing 256 KiB of console output"
    assert res.success is True


def test_console_output_goes_to_the_log_file(start, tmp_path):
    mark, log = tmp_path / "mark", tmp_path / "logs" / "live.log"
    _, res = start(CHATTY, until=lambda proc: mark.exists(), log_file=str(log))
    assert (res.log_file, res.artifacts) == (str(log), [str(log)])
    text = log.read_text(encoding="utf-8")
    assert text.startswith("=== EoSim QEMU Live Log ===\nPlatform: live\nArch: arm\n")
    assert text.rstrip().endswith("console end")


def test_an_immediate_exit_reports_the_reason_and_the_code(start):
    _, res = start(REFUSES, until=lambda proc: proc.poll() is not None)
    assert (res.success, res.exit_code) == (False, 3)
    assert res.stderr == (
        "QEMU exited immediately: qemu-system-arm: -machine nosuch: unsupported machine type"
    )
