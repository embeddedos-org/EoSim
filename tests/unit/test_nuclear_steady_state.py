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
    # The rods snap to the target on tick 1, so pin the step and the ceiling too.
    assert powers[0] == pytest.approx(target, abs=2)
    # 6-sigma ceiling: 50 ticks x 200 seeds of gauss(0, 0.5) tops out near 102.0,
    # so 102 itself flakes (seeds 85, 193 reach 102.03 / 102.00). 103 still
    # pins no overshoot while leaving the noise room it needs.
    assert max(powers) <= 103


def test_other_scenarios_unchanged():
    sim, powers = _run("scram", 0)
    assert sim.state["control_rod_pct"] == 100
    assert max(powers) < 5
    sim, _ = _run("startup_sequence", 0, ticks=10)
    assert sim.state["control_rod_pct"] == 95


def test_steady_state_cannot_override_a_scram():
    """A scram latches until reset(): loading steady_state must not withdraw the rods."""
    random.seed(0)
    sim = NuclearSimulator(FakeVM())
    sim.setup()
    sim.load_scenario("scram")
    for _ in range(5):
        sim.tick()
    assert sim.state["control_rod_pct"] == 100
    assert sim.state["scram_active"]
    sim.load_scenario("steady_state")
    for _ in range(5):
        sim.tick()
    assert sim.state["control_rod_pct"] == 100
    assert sim.state["reactor_power_pct"] < 5
    assert sim.state["scram_active"]
    # reset() is the only way to clear a scram; steady_state works again after it.
    sim.reset()
    sim.setup()
    sim.load_scenario("steady_state")
    for _ in range(5):
        sim.tick()
    assert sim.state["control_rod_pct"] == 0
    assert abs(sim.state["reactor_power_pct"] - 100) < 5
    assert not sim.state["scram_active"]
