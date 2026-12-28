# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""A session whose simulator has exited is reported as exited by the server that launched it."""

import time

import pytest

from eosim.mcp import tools


@pytest.fixture
def exited_session(tmp_path, monkeypatch):
    """Launch arm-mcu without firmware (it exits at once) and wait for its last line."""
    monkeypatch.chdir(tmp_path)
    launch = tools.call_tool("sim_launch", {"platform": "arm-mcu", "timeout": 5, "dry_run": False})
    deadline = time.monotonic() + 30
    status = {}
    while time.monotonic() < deadline:
        status = tools.call_tool("sim_status", {"session_id": launch["session_id"]})
        log = (tmp_path / launch["log_file"]).read_text(encoding="utf-8", errors="replace")
        if status["state"] == "exited":
            break
        if "nothing was executed" in log:
            # The process is ending; give it a moment, not the full deadline.
            deadline = min(deadline, time.monotonic() + 3)
        time.sleep(0.05)
    return launch, status


def test_exited_simulator_is_not_reported_running(exited_session):
    _, status = exited_session
    assert status["state"] == "exited"
    assert "uptime_seconds" not in status


def test_gpio_poke_is_refused_for_the_exited_session(exited_session, tmp_path):
    launch, _ = exited_session
    poke = {"session_id": launch["session_id"], "pin": 1, "value": 1, "dry_run": False}
    res = tools.call_tool("gpio_poke", poke)
    assert res["ok"] is False
    assert "is not running" in res["error"]
    assert not list((tmp_path / "out" / "logs").glob("*.gpio.jsonl"))
