# SPDX-License-Identifier: MIT
"""Regression test: time_to_limit must start from the current temperature."""

from eosim.analysis.thermal import ThermalModel

AMBIENT_C = 25.0
R_TH_CW = 10.0
C_TH_JC = 5.0
POWER_W = 8.0  # steady state = 25 + 8*10 = 105 C, well above the 85 C limit
LIMIT_C = 85.0
DT_S = 0.01
# 2877 steps of 0.01 s leaves the model at ~60 C: hot, but still strictly
# between ambient and the limit, so time_to_limit has real work to do.
WARMUP_STEPS = 2877


def _model():
    return ThermalModel(
        ambient_c=AMBIENT_C,
        thermal_resistance_cw=R_TH_CW,
        thermal_capacitance_jc=C_TH_JC,
    )


def test_time_to_limit_uses_current_temperature():
    """time_to_limit must measure the distance left from where the model
    actually is, not restart the climb from ambient.

    The model is deterministic and time-invariant, so the heating already
    done plus the time still to go must equal the time from cold:

        elapsed + time_to_limit(hot) == time_to_limit(cold)

    An implementation that starts from ambient reports the cold figure for
    both and breaks that identity.
    """
    model = _model()
    for _ in range(WARMUP_STEPS):
        model.step(POWER_W, dt_s=DT_S)

    elapsed_s = WARMUP_STEPS * DT_S

    # Precondition: strictly between ambient and the limit. If the warm-up
    # overshot the limit, time_to_limit would trivially return 0 and the
    # assertions below would no longer test the timing behaviour at all.
    assert AMBIENT_C < model.temperature_c < LIMIT_C, (
        f"warm-up must leave the model between {AMBIENT_C} C and {LIMIT_C} C, "
        f"got {model.temperature_c:.2f} C"
    )

    ttl_hot = model.time_to_limit(POWER_W, limit_c=LIMIT_C, dt_s=DT_S)
    ttl_cold = _model().time_to_limit(POWER_W, limit_c=LIMIT_C, dt_s=DT_S)

    # A real, non-degenerate estimate: neither zero nor the cold figure.
    assert ttl_hot > 0.0, "a model below the limit must report time remaining"
    assert ttl_hot < ttl_cold, (
        f"time_to_limit from {model.temperature_c:.1f} C ({ttl_hot:.2f} s) "
        f"should be less than from ambient ({ttl_cold:.2f} s)"
    )

    # The discriminating check: the clock must add up. Both figures are
    # accumulated in dt_s steps, so allow one step of quantisation error.
    # Starting from ambient instead leaves a residual of the whole warm-up
    # (~28.77 s), which is nowhere near this tolerance.
    residual_s = abs(elapsed_s + ttl_hot - ttl_cold)
    assert residual_s <= DT_S, (
        f"elapsed ({elapsed_s:.2f} s) + remaining ({ttl_hot:.2f} s) "
        f"= {elapsed_s + ttl_hot:.2f} s should equal the time from cold "
        f"({ttl_cold:.2f} s); residual {residual_s:.2f} s"
    )
