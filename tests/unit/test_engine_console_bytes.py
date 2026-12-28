# SPDX-License-Identifier: MIT
"""Console output that is not valid UTF-8 must not lose the run.

A small Python script stands in for the emulator, so the bytes pass through a
real process.
"""

import subprocess
import sys

import pytest

from eosim.core.platform import Platform, QemuConfig
from eosim.engine import backend
from eosim.engine.backend import QemuEngine, RenodeEngine

SCRIPT = """
import sys
sys.stdout.buffer.write(b"\\xff\\xfe boot \\xc2\\xb5C\\nboard login: ")
sys.stderr.buffer.write(b"\\x80 warning")
"""


@pytest.mark.parametrize("engine", [QemuEngine, RenodeEngine])
def test_undecodable_bytes_are_replaced(engine, tmp_path, monkeypatch):
    real_run = subprocess.run
    monkeypatch.setattr(backend.shutil, "which", lambda name: "/usr/bin/" + name)
    monkeypatch.setattr(
        backend.subprocess, "run", lambda cmd, **kw: real_run([sys.executable, "-c", SCRIPT], **kw)
    )
    (tmp_path / "board.resc").write_text("")
    plat = Platform(
        name="board", arch="arm", source_dir=str(tmp_path), resc="board.resc", qemu=QemuConfig()
    )
    log = tmp_path / "logs" / "run.log"
    res = engine.run(plat, timeout=30, log_file=str(log))
    assert (res.success, res.exit_code, res.boot_detected) == (True, 0, True)
    assert res.stdout == "\ufffd\ufffd boot \u00b5C\nboard login: "
    assert res.stderr == "\ufffd warning"
    assert "board login:" in log.read_text(encoding="utf-8")
