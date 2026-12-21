# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Thermal simulation and analysis."""

import math


class ThermalModel:
    """Simple lumped-parameter thermal model."""

    def __init__(self, ambient_c=25.0, thermal_resistance_cw=10.0, thermal_capacitance_jc=5.0):
        self.ambient_c = ambient_c
        self.r_th = thermal_resistance_cw  # C/W
        self.c_th = thermal_capacitance_jc  # J/C
        self.temperature_c = ambient_c

    def step(self, power_w, dt_s=0.01):
        delta = (power_w - (self.temperature_c - self.ambient_c) / self.r_th) * dt_s / self.c_th
        self.temperature_c += delta
        return self.temperature_c

    def steady_state(self, power_w):
        return self.ambient_c + power_w * self.r_th

    def time_to_limit(self, power_w, limit_c=85.0, dt_s=0.01):
        """Seconds of ``step(power_w, dt_s)`` calls until the limit is reached.

        Returns ``inf`` only when the limit is unreachable, i.e. when the
        steady state at ``power_w`` does not exceed it. The step count is
        solved in closed form from the same forward-Euler recurrence that
        ``step()`` applies, so slow models are not cut off at a fixed horizon
        and the cost does not grow with the time to the limit.
        """
        temp = self.temperature_c
        if temp >= limit_c:
            return 0.0
        t_ss = self.steady_state(power_w)
        if t_ss <= limit_c:
            return float("inf")
        # Each step shrinks the distance to the steady state by this factor.
        decay = 1.0 - dt_s / (self.r_th * self.c_th)
        if decay <= 0.0:
            # One step reaches or overshoots the steady state, which is above the limit.
            return dt_s
        steps = math.ceil(math.log((t_ss - limit_c) / (t_ss - temp)) / math.log(decay))
        return steps * dt_s
