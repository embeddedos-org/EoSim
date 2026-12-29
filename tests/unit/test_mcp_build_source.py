# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests for #321: sim_build refuses a directory that is not an EoS tree."""

import pytest

from eosim.integrations import eos_runner
from eosim.mcp.tools import call_tool


@pytest.fixture
def builds(monkeypatch):
    calls = []
    monkeypatch.setattr(eos_runner, "build_eos", lambda src: calls.append(src) or (True, "ok"))
    return calls


@pytest.mark.parametrize("dry_run", [True, False])
def test_directory_without_cmakelists_is_refused(tmp_path, builds, dry_run):
    res = call_tool("sim_build", {"source": str(tmp_path), "dry_run": dry_run})
    assert res["ok"] is False
    assert "no CMakeLists.txt" in res["error"]
    assert builds == []


def test_eos_tree_is_built(tmp_path, builds):
    (tmp_path / "CMakeLists.txt").write_text("", encoding="utf-8")
    res = call_tool("sim_build", {"source": str(tmp_path), "dry_run": False})
    assert res["ok"] is True
    assert builds == [str(tmp_path)]
