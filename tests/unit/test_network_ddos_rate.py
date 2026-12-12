# SPDX-License-Identifier: MIT
"""Regression test: the ddos_mitigation scenario must report its attack traffic rate."""

import random

import pytest

from eosim.engine.native.simulators.network import NetworkSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _run(scenario, seed, ticks=50, sim=None):
    if sim is None:
        random.seed(seed)
        sim = NetworkSimulator(FakeVM())
        sim.setup()
    if scenario:
        sim.load_scenario(scenario)
    rates = []
    for _ in range(ticks):
        sim.tick()
        rates.append(sim.state["packets_per_sec"])
    return sim, rates


@pytest.mark.parametrize("seed", range(200))
def test_ddos_mitigation_reports_the_attack_rate(seed):
    sim, rates = _run("ddos_mitigation", seed)
    # The scenario draws 500000 +/- 50000 packets/s each tick; 250000 is 5 sigma
    # below it and 25x the normal 10000 packets/s, so every tick must clear it.
    assert min(rates) > 250000, rates
    assert sum(rates) / len(rates) == pytest.approx(500000, rel=0.05)
    # The rest of the scenario keeps working as before.
    assert sim.state["cpu_util_pct"] > 50
    assert sim.state["dropped_packets"] >= 100 * len(rates)


@pytest.mark.parametrize(
    "scenario", ["", "routing_table_update", "failover", "vlan_config", "traffic_shaping"]
)
@pytest.mark.parametrize("seed", range(20))
def test_other_scenarios_keep_the_normal_rate(scenario, seed):
    _, rates = _run(scenario, seed)
    # 10000 +/- 500 packets/s; the bounds are 10 sigma either side.
    assert all(5000 < r < 15000 for r in rates), rates


@pytest.mark.parametrize("seed", range(20))
def test_rate_returns_to_normal_after_the_attack(seed):
    sim, attack = _run("ddos_mitigation", seed, ticks=20)
    assert min(attack) > 250000
    _, after = _run("failover", seed, ticks=20, sim=sim)
    assert all(5000 < r < 15000 for r in after), after
