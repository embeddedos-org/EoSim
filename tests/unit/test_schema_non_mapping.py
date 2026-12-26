# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests for #300: a platform.yml that is not a mapping is a validation error."""

import pytest
from click.testing import CliRunner

from eosim.cli.main import cli
from eosim.core.schema import validate_platform


@pytest.mark.parametrize(
    "data, kind",
    [
        (None, "NoneType"),
        ([], "list"),
        (["name: x"], "list"),
        ("just a string", "str"),
        (42, "int"),
    ],
)
def test_non_mapping_is_reported(data, kind):
    assert validate_platform(data) == [f"platform config must be a mapping, got {kind}"]


@pytest.mark.parametrize("content", ["", "- a\n- b\n", "just a string\n"])
def test_cli_validate_reports_error_without_traceback(tmp_path, content):
    cfg = tmp_path / "platform.yml"
    cfg.write_text(content, encoding="utf-8")
    result = CliRunner().invoke(cli, ["validate", str(cfg)])
    assert result.exit_code == 1
    assert result.exception is None or isinstance(result.exception, SystemExit)
    assert "ERROR: platform config must be a mapping" in result.output


def test_mapping_is_still_validated():
    """Guard: a mapping keeps the existing field checks."""
    assert validate_platform({}) == [
        "missing required field: name",
        "missing required field: arch",
        "missing required field: engine",
    ]
