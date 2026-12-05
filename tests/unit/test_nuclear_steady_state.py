# SPDX-License-Identifier: MIT
"""Regression test: the steady_state scenario must hold the reactor at full power."""
import random

import pytest

from eosim.engine.native.simulators.nuclear import NuclearSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _run(scenario, seed, ticks=50):
    random.seed(seed)
    sim = NuclearSimulator(FakeVM())
    sim.setup()
    sim.load_scenario(scenario)
    powers = []
    for _ in range(ticks):
        sim.tick()
        powers.append(sim.state["reactor_power_pct"])
    return sim, powers


@pytest.mark.parametrize("seed", range(200))
def test_steady_state_runs_at_configured_power(seed):
    target = NuclearSimulator.SCENARIOS["steady_state"]["power_pct"]
    sim, powers = _run("steady_state", seed)
    assert sim.state["control_rod_pct"] == 100 - target
    # Gaussian noise (sigma 0.5 %) only; every tick stays near full power.
    assert all(abs(p - target) < 5 for p in powers), powers
    assert sim.state["coolant_temp_c"] > 250
    assert not sim.state["scram_active"]


def test_other_scenarios_unchanged():
    sim, powers = _run("scram", 0)
    assert sim.state["control_rod_pct"] == 100
    assert max(powers) < 5
    sim, _ = _run("startup_sequence", 0, ticks=10)
    assert sim.state["control_rod_pct"] == 95
