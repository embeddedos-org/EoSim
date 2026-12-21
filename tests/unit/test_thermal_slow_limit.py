# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests for #288: time_to_limit must not give up after one hour."""

import math

from eosim.analysis.thermal import ThermalModel


def _slow_model():
    # tau = R * C = 5000 s: the 10 W steady state is 125 C, above the 85 C
    # limit, and the crossing takes well over an hour.
    return ThermalModel(ambient_c=25.0, thermal_resistance_cw=10.0, thermal_capacitance_jc=500.0)


def test_slow_model_reports_finite_time_to_reachable_limit():
    model = _slow_model()
    tau = model.r_th * model.c_th
    analytic_s = -tau * math.log((125.0 - 85.0) / (125.0 - 25.0))  # ~4581.5 s

    ttl = model.time_to_limit(10.0, limit_c=85.0)

    assert math.isfinite(ttl), "the limit is below the steady state, so it is reached"
    assert ttl > 3600.0
    assert abs(ttl - analytic_s) < 1.0, f"expected ~{analytic_s:.1f} s, got {ttl}"


def test_time_to_limit_matches_stepping_the_model():
    """The reported time is the number of step() calls that first reach the limit."""
    model = _slow_model()
    dt_s = 1.0
    ttl = model.time_to_limit(10.0, limit_c=85.0, dt_s=dt_s)
    steps = round(ttl / dt_s)

    for _ in range(steps - 1):
        model.step(10.0, dt_s=dt_s)
    assert model.temperature_c < 85.0
    model.step(10.0, dt_s=dt_s)
    assert model.temperature_c >= 85.0


def test_unreachable_limit_is_inf():
    """Guard: a steady state at or below the limit still reports inf (also true before the fix)."""
    model = _slow_model()
    assert model.time_to_limit(6.0, limit_c=85.0) == float("inf")  # steady state exactly 85 C
    assert model.time_to_limit(2.0, limit_c=85.0) == float("inf")


def test_already_at_limit_is_zero():
    """Guard: a model already at the limit needs no time (also true before the fix)."""
    model = _slow_model()
    model.temperature_c = 90.0
    assert model.time_to_limit(10.0, limit_c=85.0) == 0.0
