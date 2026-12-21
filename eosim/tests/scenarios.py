# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Advanced test scenarios — boot, peripheral, networking."""

import yaml

from eosim.tests.runner import CheckResult


def load_scenario(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def run_scenario(scenario: dict, sim_stdout: str, duration: float) -> list[CheckResult]:
    results = []
    for step in scenario.get("steps", []):
        stype = step.get("type", "")
        if stype == "wait_for":
            pattern = step.get("pattern", "")
            passed = pattern in sim_stdout
            results.append(
                CheckResult(
                    name=f"wait_for: {pattern}",
                    passed=passed,
                    message="found" if passed else "not found",
                )
            )
        elif stype == "assert_no":
            pattern = step.get("pattern", "")
            passed = pattern not in sim_stdout
            results.append(
                CheckResult(
                    name=f"assert_no: {pattern}",
                    passed=passed,
                    message="absent" if passed else "found (unexpected)",
                )
            )
        elif stype == "timing":
            max_s = step.get("max_seconds", 60)
            passed = duration <= max_s
            results.append(
                CheckResult(name="timing <= %ds" % max_s, passed=passed, message=f"{duration:.1f}s")
            )
        elif stype == "count_matches":
            pattern = step.get("pattern", "")
            expected = step.get("min_count", 1)
            count = sim_stdout.count(pattern)
            passed = count >= expected
            results.append(
                CheckResult(
                    name="count(%s) >= %d" % (pattern, expected),
                    passed=passed,
                    message="got %d" % count,
                )
            )
        else:
            # A misspelled step must fail the scenario, as run_checks() does
            # for an unknown check type, rather than drop out unchecked.
            results.append(CheckResult(name=stype, passed=False, message="unknown step type"))
    return results
