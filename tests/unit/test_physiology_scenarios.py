# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests: a physiology scenario sets the vitals it names (#182)."""

import random

import pytest

from eosim.engine.native.simulators.physiology import PhysiologySimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


# Scenario key -> (state key, tolerance after the scenario has settled).
NAMED_VITALS = {
    "hr": ("heart_rate", 3),
    "spo2": ("spo2", 2),
    "rr": ("respiratory_rate", 2),
    "bp_sys": ("bp_sys", 4),
    "bp_dia": ("bp_dia", 4),
}


def _patient(seed=1):
    random.seed(seed)
    sim = PhysiologySimulator(FakeVM())
    sim.setup()
    return sim


@pytest.mark.parametrize("seed", range(3))
@pytest.mark.parametrize("scenario", sorted(PhysiologySimulator.SCENARIOS))
def test_each_scenario_holds_the_vitals_it_names(scenario, seed):
    sim = _patient(seed)
    sim.load_scenario(scenario)
    cfg = PhysiologySimulator.SCENARIOS[scenario]
    named = [k for k in NAMED_VITALS if k in cfg]
    assert named
    for tick in range(500):
        sim.tick()
        if tick < 50:
            continue
        state = sim.get_state()
        for key in named:
            state_key, tolerance = NAMED_VITALS[key]
            assert abs(state[state_key] - cfg[key]) <= tolerance, (tick, key, state[state_key])


def test_cardiac_arrest_is_not_a_healthy_patient():
    sim = _patient()
    sim.load_scenario("cardiac_arrest")
    for _ in range(500):
        sim.tick()
    state = sim.get_state()
    assert state["heart_rate"] <= 3
    assert state["cardiac_output_lpm"] < 0.5
    assert state["spo2"] <= 62
    assert state["bp_sys"] <= 4
    assert state["bp_dia"] <= 4
    assert state["map"] <= 4


def test_scenario_shows_in_the_tick_it_is_loaded_on():
    sim = _patient()
    sim.load_scenario("hemorrhage")
    sim.tick()
    state = sim.get_state()
    assert state["heart_rate"] > 78
    assert state["bp_sys"] < 115


def test_drug_administration_decays_with_its_half_life():
    sim = _patient()
    sim.load_scenario("drug_administration")
    cfg = PhysiologySimulator.SCENARIOS["drug_administration"]
    half_life_ticks = int(cfg["drug_half_life_min"] * 60 / PhysiologySimulator.TICK_S)
    sim.tick()
    first = sim.get_state()["drug_concentration"]
    assert 0 < first <= cfg["drug_dose_mg"]
    previous = first
    for _ in range(half_life_ticks - 1):
        sim.tick()
        current = sim.get_state()["drug_concentration"]
        assert current <= previous
        previous = current
    assert sim.get_state()["drug_concentration"] == pytest.approx(
        cfg["drug_dose_mg"] / 2, abs=0.001
    )


def test_no_scenario_gives_no_drug():
    """Guard: without drug_administration the drug level stays at zero."""
    sim = _patient()
    sim.load_scenario("normal_vitals")
    for _ in range(100):
        sim.tick()
    assert sim.get_state()["drug_concentration"] == 0.0
