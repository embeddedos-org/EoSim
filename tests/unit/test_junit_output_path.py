# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""generate_junit() accepts an output file name with no directory part."""

import xml.etree.ElementTree as ET

import pytest

from eosim.artifacts import generate_junit


@pytest.mark.parametrize("output", ["junit.xml", "reports/junit.xml"])
def test_report_is_written_relative_to_the_working_directory(tmp_path, monkeypatch, output):
    monkeypatch.chdir(tmp_path)
    assert generate_junit([{"platform": "stm32f4", "success": True}], output) == output
    assert ET.parse(tmp_path / output).getroot().get("tests") == "1"
