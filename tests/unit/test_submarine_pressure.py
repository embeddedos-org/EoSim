# SPDX-License-Identifier: MIT
"""Regression test: the submarine's pressure sensor follows the reported depth.

tick() clamps the new depth to 0..500 m for state["depth_m"], but set the
pressure sensor from the unclamped value. Once emergency_surface had brought
the boat to the surface, every tick computed a depth of -0.5 m, so the sensor
read about 96.3 kPa (below sea-level pressure) while depth_m read 0.
"""

import random

import pytest

from eosim.engine.native.simulators.submarine import SubmarineSimulator

SEA_LEVEL_KPA = 101.325
KPA_PER_M = 10.1


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _expected_kpa(depth_m):
    return SEA_LEVEL_KPA + depth_m * KPA_PER_M


def _run(seed, plan):
    """Run (scenario, ticks) steps; yield (scenario, depth_m, pressure_kpa) per tick."""
    random.seed(seed)
    sim = SubmarineSimulator(FakeVM())
    sim.setup()
    sensor = sim.vm.peripherals["pressure0"]
    for scenario, ticks in plan:
        sim.load_scenario(scenario)
        for _ in range(ticks):
            sim.tick()
            yield scenario, sim.state["depth_m"], sensor.pressure_kpa


@pytest.mark.parametrize("seed", range(20))
def test_emergency_surface_at_the_surface_reads_sea_level(seed):
    # The boat starts on the surface; blowing ballast there must not read
    # below sea-level pressure.
    for _, depth, kpa in _run(seed, [("emergency_surface", 50)]):
        assert depth == 0
        assert kpa == pytest.approx(SEA_LEVEL_KPA)


@pytest.mark.parametrize("seed", range(20))
def test_pressure_matches_depth_through_dive_and_surface(seed):
    # Dive to the 100 m target, then surface and stay there.
    plan = [("dive_sequence", 600), ("emergency_surface", 300)]
    surfaced = 0
    for scenario, depth, kpa in _run(seed, plan):
        assert 0 <= depth <= 500
        assert kpa == pytest.approx(_expected_kpa(depth)), (scenario, depth, kpa)
        assert kpa >= SEA_LEVEL_KPA - 1e-9
        if scenario == "emergency_surface" and depth == 0:
            surfaced += 1
    # The plan does reach the surface and spends many ticks there.
    assert surfaced > 50


@pytest.mark.parametrize("seed", range(5))
def test_pressure_matches_depth_at_the_500_m_floor(seed):
    random.seed(seed)
    sim = SubmarineSimulator(FakeVM())
    sim.setup()
    sim.state["depth_m"] = 500
    sim.state["buoyancy"] = 2.0
    sim.tick()
    assert sim.state["depth_m"] == 500
    assert sim.vm.peripherals["pressure0"].pressure_kpa == pytest.approx(_expected_kpa(500))
