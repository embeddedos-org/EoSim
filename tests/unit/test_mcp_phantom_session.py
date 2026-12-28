# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests for #319: the log `eosim run` writes is not an MCP session."""

import json

import pytest

from eosim.mcp.tools import call_tool

SESSION = "0123456789ab"


@pytest.fixture
def logs(tmp_path):
    """What one sim_launch of arm-mcu leaves in its log directory."""
    (tmp_path / "arm-mcu.log").write_text("=== EoSim Native Log ===\n", encoding="utf-8")
    (tmp_path / f"arm-mcu-{SESSION}.log").write_text("console\n", encoding="utf-8")
    (tmp_path / f"arm-mcu-{SESSION}.session.json").write_text(
        json.dumps({"session_id": SESSION, "pid": 0, "platform": "arm-mcu"}), encoding="utf-8"
    )
    return str(tmp_path)


@pytest.mark.parametrize("tool", ["sim_status", "console_tail"])
def test_platform_name_suffix_is_not_a_session(logs, tool):
    res = call_tool(tool, {"session_id": "mcu", "log_dir": logs})
    assert res["ok"] is False
    assert "'mcu'" in res["error"]


def test_real_session_is_still_found(logs):
    assert call_tool("sim_status", {"session_id": SESSION, "log_dir": logs})["state"] == "exited"
    tail = call_tool("console_tail", {"session_id": SESSION, "log_dir": logs})
    assert tail["lines"] == ["console"]
