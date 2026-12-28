# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""collect_artifacts() works when the run already logged into the output directory."""

import json

from eosim.artifacts import collect_artifacts
from eosim.engine.backend import SimResult


def test_log_already_in_the_output_directory_is_listed_not_copied(tmp_path):
    log = tmp_path / "board.log"
    log.write_text("boot ok", encoding="utf-8")
    manifest = collect_artifacts(SimResult(platform="board", log_file=str(log)), str(tmp_path))
    assert manifest["artifacts"] == [str(log), str(tmp_path / "board-report.json")]
    assert log.read_text(encoding="utf-8") == "boot ok"
    report = json.loads((tmp_path / "board-report.json").read_text(encoding="utf-8"))
    assert report["artifacts"] == [str(log)]


def test_stale_copy_from_an_earlier_run_is_replaced(tmp_path):
    (tmp_path / "logs").mkdir()
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "board.log").write_text("old", encoding="utf-8")
    log = tmp_path / "logs" / "board.log"
    log.write_text("new", encoding="utf-8")
    collect_artifacts(SimResult(platform="board", log_file=str(log)), str(tmp_path / "out"))
    assert (tmp_path / "out" / "board.log").read_text(encoding="utf-8") == "new"
