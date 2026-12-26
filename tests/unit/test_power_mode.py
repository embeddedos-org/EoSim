# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests for #289: PowerAnalyzer.measure must reject unknown modes."""

import pytest

from eosim.analysis.power import PowerAnalyzer, PowerProfile


def _analyzer():
    pa = PowerAnalyzer()
    pa.add_profile(
        "mcu",
        PowerProfile(
            voltage_v=3.3, current_active_ma=50.0, current_sleep_ma=0.01, current_deep_sleep_ua=1.0
        ),
    )
    return pa


@pytest.mark.parametrize("mode", ["Active", "sleeep", "bogus", "deep-sleep", ""])
def test_unknown_mode_raises_and_records_nothing(mode):
    pa = _analyzer()
    with pytest.raises(ValueError, match=repr(mode)):
        pa.measure("mcu", mode=mode)
    assert pa.measurements == []


def test_known_modes_use_their_own_current():
    """Guard: the three documented modes keep their values (also true before the fix)."""
    pa = _analyzer()
    assert pa.measure("mcu", mode="active")["power_mw"] == pytest.approx(165.0)
    assert pa.measure("mcu", mode="sleep")["power_mw"] == pytest.approx(0.033)
    assert pa.measure("mcu", mode="deep_sleep")["power_mw"] == pytest.approx(0.0033)


def test_unknown_profile_still_returns_empty():
    """Guard: an unknown profile keeps returning {} (also true before the fix)."""
    assert _analyzer().measure("nope", mode="active") == {}
