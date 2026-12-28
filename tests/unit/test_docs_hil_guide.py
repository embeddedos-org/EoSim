# SPDX-License-Identifier: MIT
"""Every `eosim hil` command line in the HIL guide must be accepted by the CLI."""

import re
import shlex
from pathlib import Path

import pytest

from eosim.cli.main import cli
from eosim.integrations.openocd import ADAPTER_CONFIGS, TARGET_CONFIGS

ROOT = Path(__file__).resolve().parents[2]


def _copies(doc):
    """The document and its copy in llms-full.txt."""
    text = (ROOT / "llms-full.txt").read_text(encoding="utf-8")
    parts = re.split(r"^# === (docs/\S+) ===\n", text, flags=re.M)
    return [
        pytest.param((ROOT / doc).read_text(encoding="utf-8"), id=doc),
        pytest.param(dict(zip(parts[1::2], parts[2::2]))[doc], id="llms-full.txt:" + doc),
    ]


@pytest.mark.parametrize("text", _copies("docs/hil-guide.md"))
def test_hil_commands_parse(text, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for name in ("firmware.elf", "firmware.bin"):
        (tmp_path / name).touch()  # `flash` checks that the file exists
    lines = re.findall(r"(?:^|`)eosim (hil [^`\n]+)", text, re.M)
    assert len(lines) >= 4
    hil = cli.commands["hil"]
    for line in lines:
        name, *args = shlex.split(line)[1:]
        params = hil.commands[name].make_context(name, args).params  # raises on a bad option
        assert params.get("adapter", "stlink") in ADAPTER_CONFIGS, line
        assert params.get("target", "stm32f4") in TARGET_CONFIGS, line
