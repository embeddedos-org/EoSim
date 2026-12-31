# SPDX-License-Identifier: MIT
"""Regression tests for #290: a duty cycle is a share of time, 0 to 100 percent."""

import pytest

from eosim.analysis.power import PowerAnalyzer, PowerProfile


def _analyzer():
    pa = PowerAnalyzer()
    pa.add_profile("mcu", PowerProfile(current_active_ma=10.0, current_sleep_ma=20.0))
    return pa


@pytest.mark.parametrize("pct", [-50, -0.1, 100.1, 150, 200, float("nan")])
def test_out_of_range_duty_cycle_is_refused(pct):
    with pytest.raises(ValueError, match="duty_cycle_pct"):
        _analyzer().estimate_battery_life("mcu", 1000, duty_cycle_pct=pct)


@pytest.mark.parametrize("pct, hours", [(0, 50.0), (50, 1000 / 15), (100, 100.0)])
def test_the_whole_valid_range_is_accepted(pct, hours):
    assert _analyzer().estimate_battery_life("mcu", 1000, duty_cycle_pct=pct) == pytest.approx(
        hours
    )
