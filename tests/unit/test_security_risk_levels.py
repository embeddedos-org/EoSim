# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests for #303: risk_score must not score unknown levels as medium."""

import pytest

from eosim.analysis.security import SecurityAnalyzer, ThreatModel


def _score(impact, likelihood):
    sa = SecurityAnalyzer()
    sa.add_threat(
        ThreatModel(asset="ecu", threat="tampering", impact=impact, likelihood=likelihood)
    )
    return sa.risk_score()


def test_capitalised_levels_score_as_their_level():
    assert _score("Critical", "High") == 12
    assert _score("HIGH", "Low") == 3


@pytest.mark.parametrize(
    "impact,likelihood,bad",
    [
        ("catastrophic", "high", "catastrophic"),
        ("crit", "high", "crit"),
        ("critical", "certain", "certain"),
        ("critical", "hgh", "hgh"),
        (None, "high", "None"),
    ],
)
def test_unknown_level_raises_naming_it(impact, likelihood, bad):
    with pytest.raises(ValueError, match=bad):
        _score(impact, likelihood)


def test_report_raises_for_unknown_level():
    sa = SecurityAnalyzer()
    sa.add_threat(ThreatModel(asset="ecu", threat="t", impact="catastrophic"))
    with pytest.raises(ValueError, match="catastrophic"):
        sa.report()


def test_known_levels_and_mitigated_threats():
    """Guard: lowercase levels keep their scores and mitigated threats are not
    scored (also true before the fix)."""
    assert _score("critical", "high") == 12
    assert _score("low", "low") == 1
    sa = SecurityAnalyzer()
    sa.add_threat(ThreatModel(asset="ecu", threat="t", impact="critical", likelihood="high"))
    sa.mitigate("ecu", "secure boot")
    assert sa.risk_score() == 0
