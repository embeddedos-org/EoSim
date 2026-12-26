# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""The energy simulator's MPPT voltage is never negative (#245)."""

import random

import pytest

from eosim.engine.native.simulators.energy import EnergySimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


@pytest.fixture
def sim():
    random.seed(1)
    s = EnergySimulator(FakeVM())
    s.setup()
    s.load_scenario("mppt_tracking")
    return s


def test_mppt_voltage_is_never_negative_at_night(sim):
    # Ticks 1..599 are simulated midnight to 6 am; with the noise on the solar
    # model, the ticks that read 0 W are the ones where the voltage is noise alone.
    readings = []
    for _ in range(599):
        sim.tick()
        if sim.state["solar_power_w"] == 0:
            readings.append(sim.state["mppt_voltage"])
    assert len(readings) > 200
    # Unfixed, about one tick in five read below 0 V (113 in the first 500).
    assert min(readings) >= 0.0
    # The noise is still there: some nights read above 0 V.
    assert max(readings) > 0.0


def test_mppt_voltage_is_never_negative_over_a_day(sim):
    for _ in range(2400):
        sim.tick()
        assert sim.state["mppt_voltage"] >= 0.0


def test_mppt_voltage_tracks_solar_power_at_noon(sim):
    """Guard: by day the voltage is still 0.12 V per watt plus noise."""
    for _ in range(1200):
        sim.tick()
    expected = sim.state["solar_power_w"] * 0.12
    assert expected > 300
    assert sim.state["mppt_voltage"] == pytest.approx(expected, abs=2.5)
