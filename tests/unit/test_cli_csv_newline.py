# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests: a newline inside a CSV field survives Windows stdout (#196).

These run on any OS. Windows is simulated with ``os.linesep`` set to "\\r\\n"
and stdout replaced by a ``TextIOWrapper(newline="\\r\\n")``, which translates
every "\\n" written through it the way Windows text-mode stdout does.
"""

import csv
import io
import os
import sys
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from eosim.cli.main import cli

HEADER = ["name", "arch", "engine", "vendor", "class", "soc", "domain"]
PLATFORM = SimpleNamespace(
    name="esp32,rev3",
    arch='say "hi"',
    engine="line1\nline2",
    vendor="cr\rinside",
    platform_class="mcu",
    soc="esp32",
    domain="iot",
)
ROW = ["esp32,rev3", 'say "hi"', "line1\nline2", "cr\rinside", "mcu", "esp32", "iot"]


def _bytes_on_stdout(monkeypatch, linesep, stdout_newline):
    raw = io.BytesIO()
    stdout = io.TextIOWrapper(raw, encoding="utf-8", newline=stdout_newline)
    monkeypatch.setattr(os, "linesep", linesep)
    monkeypatch.setattr(sys, "stdout", stdout)
    reg = MagicMock()
    reg.filter.return_value = [PLATFORM]
    with patch("eosim.cli.main._load_registry", return_value=reg):
        cli.main(["list", "--format", "csv"], standalone_mode=False)
    stdout.flush()
    return raw.getvalue()


def test_fields_round_trip_through_windows_stdout(monkeypatch):
    on_the_wire = _bytes_on_stdout(monkeypatch, "\r\n", "\r\n")
    rows = list(csv.reader(io.StringIO(on_the_wire.decode("utf-8"), newline="")))
    assert rows == [HEADER, ROW]


def test_windows_records_end_in_one_crlf(monkeypatch):
    on_the_wire = _bytes_on_stdout(monkeypatch, "\r\n", "\r\n")
    assert on_the_wire.startswith(b"name,arch,engine,vendor,class,soc,domain\r\n")
    assert on_the_wire.endswith(b",mcu,esp32,iot\r\n")
    assert b"\r\r\n" not in on_the_wire
    assert b'"line1\nline2"' in on_the_wire


@pytest.mark.parametrize("stdout_newline", [None, "\n"])
def test_posix_output_is_unchanged(monkeypatch, stdout_newline):
    """Guard: on a "\\n" platform the bytes are the ones emitted before #196."""
    on_the_wire = _bytes_on_stdout(monkeypatch, "\n", stdout_newline)
    expected = io.StringIO()
    csv.writer(expected, lineterminator="\n").writerows([HEADER, ROW])
    assert on_the_wire == expected.getvalue().encode("utf-8")
