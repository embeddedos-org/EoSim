# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""The check types docs/platform-authoring.md offers for tests.yml exist in run_checks()."""

import re
from pathlib import Path

import pytest
import yaml

from eosim.engine.backend import SimResult
from eosim.tests.runner import run_checks
from eosim.tests.scenarios import run_scenario

ROOT = Path(__file__).resolve().parents[2]
RESULT = SimResult(success=True, exit_code=0, stdout="Booting EoS\nlogin:\n", boot_detected=True)


@pytest.fixture(params=["docs/platform-authoring.md", "llms-full.txt"])
def doc(request):
    return (ROOT / request.param).read_text(encoding="utf-8")


def section(doc, heading):
    """Text from ``heading`` to the next heading."""
    body = doc.split(f"\n{heading}\n", 1)[1]
    return re.split(r"^#+ ", body, maxsplit=1, flags=re.M)[0]


def test_every_documented_check_type_is_known(doc):
    types = re.findall(r"^\| `(\w+)` \|", section(doc, "### Check Types"), re.M)
    assert "serial_contains" in types
    unknown = [
        t for t in types if run_checks(RESULT, [{"type": t}])[0].message == "unknown check type"
    ]
    assert unknown == []


def test_documented_example_passes_against_a_booted_run(doc):
    text = doc.split("## tests.yml Reference", 1)[1]
    checks = yaml.safe_load(re.search(r"```yaml\n(.*?)```", text, re.S).group(1))["checks"]
    assert [r.name for r in run_checks(RESULT, checks) if not r.passed] == []


def test_documented_scenario_steps_are_evaluated_with_their_fields(doc):
    rows = re.findall(r"^\| `(\w+)` \| (.*?) \|", section(doc, "### Scenario steps"), re.M)
    values = {"pattern": "login:", "max_seconds": 5, "min_count": 1}
    steps = [{"type": t, **{f: values[f] for f in re.findall(r"`(\w+)`", fs)}} for t, fs in rows]
    results = run_scenario({"steps": steps}, RESULT.stdout, 2.0)
    assert [r.passed for r in results] == [step["type"] != "assert_no" for step in steps]
