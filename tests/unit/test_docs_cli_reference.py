# SPDX-License-Identifier: MIT
"""docs/cli-reference.md must have an entry for every eosim command."""

import re
from pathlib import Path

import click
import pytest

from eosim.cli.main import cli

ROOT = Path(__file__).resolve().parents[2]


def _copies(doc):
    """The document and its copy in llms-full.txt."""
    text = (ROOT / "llms-full.txt").read_text(encoding="utf-8")
    parts = re.split(r"^# === (docs/\S+) ===\n", text, flags=re.M)
    return [
        pytest.param((ROOT / doc).read_text(encoding="utf-8"), id=doc),
        pytest.param(dict(zip(parts[1::2], parts[2::2]))[doc], id="llms-full.txt:" + doc),
    ]


def _commands(group, prefix="eosim"):
    for name, command in group.commands.items():
        path = f"{prefix} {name}"
        if isinstance(command, click.Group):
            yield from _commands(command, path)
        else:
            yield path, command


@pytest.mark.parametrize("text", _copies("docs/cli-reference.md"))
def test_every_command_has_an_entry(text):
    missing = [p for p, _ in _commands(cli) if not re.search(rf"`{re.escape(p)}[ `]", text)]
    assert missing == []
