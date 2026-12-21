# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests for #301: platform fields the registry treats as text must be strings."""

import pytest
import yaml

from eosim.core.platform import discover_platforms
from eosim.core.registry import PlatformRegistry
from eosim.core.schema import validate_platform

BASE = {"name": "board", "arch": "arm", "engine": "qemu"}


@pytest.mark.parametrize(
    "key, value, kind",
    [
        ("soc", 8051, "int"),
        ("vendor", 3.5, "float"),
        ("display_name", ["a"], "list"),
        ("vendor", None, "NoneType"),
        ("soc", True, "bool"),
    ],
)
def test_non_string_optional_field_is_reported(key, value, kind):
    assert validate_platform({**BASE, key: value}) == [f"{key} must be a string, got {kind}"]


def test_issue_repro_soc_int_is_reported(tmp_path):
    """The issue's case: `soc: 8051` validated clean, then broke PlatformRegistry.search."""
    text = "name: board\narch: arm\nengine: qemu\nvendor: 3M\nsoc: 8051\n"
    data = yaml.safe_load(text)
    assert validate_platform(data) == ["soc must be a string, got int"]
    # Confirms the consequence the validator now reports (unchanged by the fix).
    (tmp_path / "board").mkdir()
    (tmp_path / "board" / "platform.yml").write_text(text, encoding="utf-8")
    reg = PlatformRegistry.from_dict(discover_platforms(str(tmp_path)))
    with pytest.raises(TypeError):
        reg.search("arm")


def test_required_none_is_reported_once_as_missing():
    """Guard: a required field left empty is reported only as missing, as before."""
    assert validate_platform({**BASE, "name": None}) == ["missing required field: name"]


def test_string_fields_still_valid():
    """Guard: a platform with every text field a string still validates clean."""
    data = {**BASE, "vendor": "ST", "soc": "STM32F4", "display_name": "Board", "class": "mcu"}
    assert validate_platform(data) == []
