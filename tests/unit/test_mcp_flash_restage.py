# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests for #320: sim_flash accepts the staged_path it returned."""

import json
import os

import pytest

from eosim.mcp.tools import call_tool


@pytest.fixture
def flash(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    def call(firmware, dry_run=False):
        args = {"platform": "arc-em", "firmware": firmware, "dry_run": dry_run}
        return call_tool("sim_flash", args)

    return call


def test_staged_path_can_be_staged_again(flash, tmp_path):
    (tmp_path / "fw.bin").write_bytes(b"image")
    staged = flash("fw.bin")["staged_path"]
    os.remove(staged + ".meta.json")

    assert flash(staged, dry_run=True)["ok"] is True
    res = flash(staged)

    assert res["ok"] is True, res
    assert res["staged_path"] == staged
    with open(staged, "rb") as f:
        assert f.read() == b"image"
    with open(res["meta_path"], encoding="utf-8") as f:
        assert json.load(f)["sha256"] == res["sha256"]


def test_new_image_with_the_same_name_replaces_the_staged_one(flash, tmp_path):
    (tmp_path / "fw.bin").write_bytes(b"old")
    staged = flash("fw.bin")["staged_path"]
    (tmp_path / "fw.bin").write_bytes(b"new")
    assert flash("fw.bin")["ok"] is True
    with open(staged, "rb") as f:
        assert f.read() == b"new"
