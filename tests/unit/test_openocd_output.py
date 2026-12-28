# SPDX-License-Identifier: MIT
"""OpenOCD's own log output must never stop OpenOCD (#351)."""

import subprocess
import sys
import time
from types import SimpleNamespace

import pytest

import eosim.integrations.openocd as oo

real_popen = subprocess.Popen


@pytest.fixture
def launch(monkeypatch):
    """launch() with a Python child in OpenOCD's place, given launch()'s own pipes or files."""
    managers = []

    def start(script, startup_wait):
        monkeypatch.setattr(oo.OpenOCDManager, "find_openocd", staticmethod(lambda: "openocd"))
        monkeypatch.setattr(
            oo.subprocess,
            "Popen",
            lambda cmd, **kw: real_popen([sys.executable, "-c", script], **kw),
        )
        mgr = oo.OpenOCDManager()
        managers.append(mgr)
        monkeypatch.setattr(oo, "time", SimpleNamespace(sleep=lambda s: startup_wait(mgr)))
        return mgr, mgr.launch()

    yield start
    for mgr in managers:
        mgr.stop()


def test_openocd_is_not_blocked_by_its_own_log(launch, tmp_path):
    mark = tmp_path / "mark"
    script = (
        "import sys, time, pathlib\n"
        "for _ in range(4000): sys.stderr.write('Info : halted due to debug-request ' * 3 + '\\n')\n"
        "sys.stderr.flush()\n"
        f"pathlib.Path({str(mark)!r}).touch()\n"
        "time.sleep(60)\n"
    )
    mgr, started = launch(script, lambda mgr: None)
    assert started is True
    deadline = time.monotonic() + 10
    while not mark.exists() and time.monotonic() < deadline:
        time.sleep(0.02)
    assert mark.exists(), "the child is still blocked writing its log"
    assert mgr.is_running


def test_an_immediate_exit_still_reports_what_openocd_said(launch):
    script = "import sys; sys.exit('Error: open failed')"
    with pytest.raises(oo.OpenOCDError, match="exited immediately: Error: open failed"):
        launch(script, lambda mgr: mgr._process.wait(timeout=30))
