# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression test for #297: the Cluster example in docs/api-reference.md must run.

The example printed ``node.role`` and ``link.from_node`` / ``link.type`` /
``link.to_node``; ClusterNode has no ``role`` and links are plain mappings, so
it raised AttributeError on the shipped example file. llms-full.txt carries a
copy of the doc, so the check runs on both copies.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _llms_section(doc):
    text = (ROOT / "llms-full.txt").read_text(encoding="utf-8")
    parts = re.split(r"^# === (docs/\S+) ===\n", text, flags=re.M)
    return dict(zip(parts[1::2], parts[2::2]))[doc]


def _copies(doc):
    return [
        pytest.param((ROOT / doc).read_text(encoding="utf-8"), id=doc),
        pytest.param(_llms_section(doc), id="llms-full.txt:" + doc),
    ]


@pytest.mark.parametrize("text", _copies("docs/api-reference.md"))
def test_api_reference_cluster_example_runs(text, monkeypatch, capsys):
    section = text.split("## Cluster Module", 1)[1].split("\n## ", 1)[0]
    code = re.search(r"```python\n(.*?)```", section, flags=re.S).group(1)
    monkeypatch.chdir(ROOT)
    namespace = {}
    exec(compile(code, "api-reference Cluster example", "exec"), namespace)
    out = capsys.readouterr().out
    assert "  gateway: arm64-linux" in out
    assert "  gateway --[uart]--> sensor-2" in out
    assert namespace["errors"] == []
