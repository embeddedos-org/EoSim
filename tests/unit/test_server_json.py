# SPDX-License-Identifier: MIT
"""server.json must satisfy the MCP Registry schema it names (2025-12-11).

The limits below are copied from that schema so the test needs no network.
"""

import json
import re
from pathlib import Path

DATA = json.loads((Path(__file__).resolve().parents[2] / "server.json").read_text(encoding="utf-8"))


def test_text_fields_are_within_the_registry_limits():
    assert re.fullmatch(r"[a-zA-Z0-9.-]+/[a-zA-Z0-9._-]+", DATA["name"])
    assert 1 <= len(DATA["description"]) <= 100
    assert len(DATA["version"]) <= 255


def test_repository_has_the_required_fields():
    assert {"url", "source"} <= set(DATA["repository"])


def test_schema_uri_is_declared():
    assert DATA["$schema"].endswith("/2025-12-11/server.schema.json")
