# SPDX-License-Identifier: MIT
"""Run the examples of docs/api-reference.md, in page order.

The blocks share one namespace, as a reader following the page would have it.
The Cluster example is left out: it is covered by #297.
"""

import re
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _copies(doc):
    """The document and its copy in llms-full.txt."""
    text = (ROOT / "llms-full.txt").read_text(encoding="utf-8")
    parts = re.split(r"^# === (docs/\S+) ===\n", text, flags=re.M)
    return [
        pytest.param((ROOT / doc).read_text(encoding="utf-8"), id=doc),
        pytest.param(dict(zip(parts[1::2], parts[2::2]))[doc], id="llms-full.txt:" + doc),
    ]


@pytest.mark.parametrize("text", _copies("docs/api-reference.md"))
def test_examples_run(text, tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(shutil, "which", lambda *a, **k: None)  # never start a real simulator
    shutil.copytree(ROOT / "eosim" / "platforms", tmp_path / "eosim" / "platforms")
    (tmp_path / "firmware.bin").write_bytes(bytes.fromhex("f000f0e7"))  # UDF: halt

    blocks = re.findall(r"^```python\n(.*?)^```", text, re.M | re.S)
    blocks = [b for b in blocks if "eosim.core.cluster" not in b]
    assert len(blocks) >= 12
    namespace = {}
    for block in blocks:
        try:
            exec(compile(block, "example", "exec"), namespace)
        except Exception as exc:
            pytest.fail(f"{type(exc).__name__}: {exc} in example:\n{block}")
    assert "FAIL" in capsys.readouterr().out  # the run_checks() loop printed its results
