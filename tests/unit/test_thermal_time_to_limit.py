# SPDX-License-Identifier: MIT
"""Regression test: time_to_limit must start from the current temperature."""

from eosim.analysis.thermal import ThermalModel


def test_time_to_limit_uses_current_temperature():
    """After stepping the model to a high temperature, time_to_limit should
    reflect the shorter remaining distance to the limit, not restart from
    ambient."""
    model = ThermalModel(ambient_c=25.0, thermal_resistance_cw=10.0,
                         thermal_capacitance_jc=5.0)
    power = 8.0  # W — steady state = 25 + 8*10 = 105 C, well above 85 C

    # Step the model until it reaches ~60 C
    for _ in range(10_000):
        model.step(power, dt_s=0.01)
    assert model.temperature_c > 55.0, "precondition: model should be hot"

    # time_to_limit from the current (hot) state must be shorter than from ambient
    ttl_hot = model.time_to_limit(power, limit_c=85.0)

    cold_model = ThermalModel(ambient_c=25.0, thermal_resistance_cw=10.0,
                              thermal_capacitance_jc=5.0)
    ttl_cold = cold_model.time_to_limit(power, limit_c=85.0)

    assert ttl_hot < ttl_cold, (
        f"time_to_limit from {model.temperature_c:.1f} C ({ttl_hot:.2f} s) "
        f"should be less than from ambient ({ttl_cold:.2f} s)"
    )
