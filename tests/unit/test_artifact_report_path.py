# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests for #299: collect_artifacts must write its report inside output_dir."""

import os

import pytest

from eosim.artifacts.manager import collect_artifacts
from eosim.engine.backend import SimResult


def _files_under(root):
    return sorted(
        os.path.relpath(os.path.join(d, f), root) for d, _, fs in os.walk(root) for f in fs
    )


@pytest.mark.parametrize(
    "platform", ["../../escaped", os.path.join("..", "escaped"), "sub/escaped"]
)
def test_platform_with_path_components_is_rejected(tmp_path, platform):
    out = tmp_path / "a" / "b" / "out"
    with pytest.raises(ValueError):
        collect_artifacts(SimResult(platform=platform, engine="qemu"), str(out))
    assert _files_under(tmp_path) == []


def test_absolute_platform_is_rejected(tmp_path):
    target = tmp_path / "elsewhere" / "escaped"
    with pytest.raises(ValueError):
        collect_artifacts(SimResult(platform=str(target), engine="qemu"), str(tmp_path / "out"))
    assert _files_under(tmp_path) == []


def test_plain_platform_report_is_inside_output_dir(tmp_path):
    """Guard: an ordinary platform name still writes <platform>-report.json in output_dir."""
    out = tmp_path / "out"
    manifest = collect_artifacts(SimResult(platform="stm32f4", engine="qemu"), str(out))
    report = os.path.join(str(out), "stm32f4-report.json")
    assert manifest["artifacts"] == [report]
    assert os.path.isfile(report)
