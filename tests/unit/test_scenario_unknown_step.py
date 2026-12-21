# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests for #293: run_scenario must fail on an unknown step type."""

from pathlib import Path

from eosim.tests.scenarios import load_scenario, run_scenario

SCENARIOS = Path(__file__).resolve().parents[1] / "scenarios"


def test_misspelled_step_fails_the_scenario():
    scenario = {"steps": [{"type": "wait_fro", "pattern": "login:"}]}
    results = run_scenario(scenario, "login:", 1.0)

    assert len(results) == 1
    assert results[0].name == "wait_fro"
    assert results[0].passed is False
    assert results[0].message == "unknown step type"
    assert not all(r.passed for r in results)


def test_step_without_type_fails():
    results = run_scenario({"steps": [{"pattern": "login:"}]}, "login:", 1.0)
    assert [r.passed for r in results] == [False]


def test_unknown_step_does_not_hide_known_ones():
    scenario = {
        "steps": [
            {"type": "wait_for", "pattern": "login:"},
            {"type": "asert_no", "pattern": "panic"},
        ]
    }
    results = run_scenario(scenario, "login:", 1.0)
    assert [r.passed for r in results] == [True, False]


def test_shipped_scenarios_have_no_unknown_steps():
    """Guard: the scenarios in tests/scenarios use only known step types
    (also true before the fix)."""
    for name in ("full_boot.yml", "rtos_boot.yml"):
        scenario = load_scenario(str(SCENARIOS / name))
        results = run_scenario(scenario, "", 0.0)
        assert len(results) == len(scenario["steps"])
        assert all(r.message != "unknown step type" for r in results)
