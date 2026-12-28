# SPDX-License-Identifier: MIT
"""The documented platform values must be the ones the validator accepts."""

import re
from pathlib import Path

import pytest

from eosim.core import schema

ROOT = Path(__file__).resolve().parents[2]
CONSTANTS = {
    "arch": schema.VALID_ARCHES,
    "engine": schema.VALID_ENGINES,
    "class": schema.VALID_CLASSES,
    "domain": schema.VALID_DOMAINS,
    "modeling": schema.VALID_MODELING,
}
NAMES = {
    "arch": "VALID_ARCHES",
    "engine": "VALID_ENGINES",
    "class": "VALID_CLASSES",
    "domain": "VALID_DOMAINS",
    "modeling": "VALID_MODELING",
}


def _copies(doc):
    """The document and its copy in llms-full.txt."""
    text = (ROOT / "llms-full.txt").read_text(encoding="utf-8")
    parts = re.split(r"^# === (docs/\S+) ===\n", text, flags=re.M)
    return [
        pytest.param((ROOT / doc).read_text(encoding="utf-8"), id=doc),
        pytest.param(dict(zip(parts[1::2], parts[2::2]))[doc], id="llms-full.txt:" + doc),
    ]


def _values(line):
    return sorted(re.findall(r"`([^`]+)`", line))


@pytest.mark.parametrize("field", CONSTANTS)
@pytest.mark.parametrize("text", _copies("docs/platform-authoring.md"))
def test_platform_authoring_lists(text, field):
    line = re.search(rf"^\*\*\w+ \(`{field}`\):\*\*\n(.+)$", text, re.M)[1]
    assert _values(line) == sorted(CONSTANTS[field])


@pytest.mark.parametrize("field", CONSTANTS)
@pytest.mark.parametrize("text", _copies("docs/api-reference.md"))
def test_api_reference_table(text, field):
    line = re.search(rf"^\| `{NAMES[field]}` \| (.+) \|$", text, re.M)[1]
    assert _values(line) == sorted(CONSTANTS[field])
