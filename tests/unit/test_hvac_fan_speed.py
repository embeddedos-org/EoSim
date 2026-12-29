# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project

"""Regression test: HVAC ventilation/eco fan speed must not ratchet to 0.

The ``else`` branch in ``tick()`` unconditionally decrements fan_speed_pct
by 5 on every tick when the mode is not ``"heat"`` or ``"cool"``.  Modes
like ``"fan"`` (ventilation) and ``"eco"`` (energy_saving) set their own
fan speed in ``_apply_scenario()``, but the else branch fires immediately
after and decreases it.  Over multiple ticks the fan speed ratchets to 0.
"""

import random

import pytest

from eosim.engine.native.simulators.hvac import HVACSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


class TestHVACFanSpeedRatchet:
    """Fan speed must hold steady for ventilation and energy_saving scenarios."""

    def _make_sim(self):
        vm = FakeVM()
        sim = HVACSimulator(vm)
        sim.setup()
        return sim

    def test_ventilation_fan_holds_at_40(self):
        random.seed(42)
        sim = self._make_sim()
        sim.load_scenario("ventilation")
        for _ in range(20):
            sim.tick()
        assert sim.state["fan_speed_pct"] == 40

    def test_energy_saving_fan_holds_at_30(self):
        random.seed(42)
        sim = self._make_sim()
        sim.load_scenario("energy_saving")
        for _ in range(20):
            sim.tick()
        assert sim.state["fan_speed_pct"] == 30

    def test_heating_fan_ramps_down_after_target(self):
        """Heating fan should still ramp down when target is reached."""
        random.seed(42)
        sim = self._make_sim()
        sim.state["room_temp_c"] = 25.0  # already above target
        sim.load_scenario("heating_cycle")
        for _ in range(20):
            sim.tick()
        assert sim.state["fan_speed_pct"] == 0
