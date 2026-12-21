# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""The ship's heading reaches the GPS, so the track follows it (#222)."""

import random

import pytest

from eosim.engine.native.simulators.maritime import MaritimeSimulator


class _VM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _cruise(heading, seed, ticks=1000):
    random.seed(seed)
    sim = MaritimeSimulator(_VM())
    sim.setup()
    sim.load_scenario("autopilot_cruise")
    gps = sim.vm.peripherals["gps0"]
    lat0, lon0 = gps.latitude, gps.longitude
    for _ in range(ticks):
        sim.state["heading_deg"] = heading
        sim.tick()
    return sim, gps.latitude - lat0, gps.longitude - lon0


@pytest.mark.parametrize("seed", range(20))
def test_heading_east_moves_longitude_not_latitude(seed):
    sim, dlat, dlon = _cruise(90, seed)
    assert sim.vm.peripherals["gps0"].heading_deg == 90
    # About 7e-4 degrees of travel; GPS noise is about 3e-5 over 1000 ticks.
    assert dlon > 5e-4
    assert abs(dlat) < 2e-4


@pytest.mark.parametrize("seed", range(20))
def test_heading_north_moves_latitude_not_longitude(seed):
    _, dlat, dlon = _cruise(0, seed)
    assert dlat > 5e-4
    assert abs(dlon) < 2e-4


@pytest.mark.parametrize("seed", range(20))
def test_heading_south_moves_latitude_down_not_longitude(seed):
    sim, dlat, dlon = _cruise(180, seed)
    assert sim.vm.peripherals["gps0"].heading_deg == 180
    assert dlat < -5e-4
    assert abs(dlon) < 2e-4


@pytest.mark.parametrize("seed", range(20))
def test_heading_west_moves_longitude_down_not_latitude(seed):
    sim, dlat, dlon = _cruise(270, seed)
    assert sim.vm.peripherals["gps0"].heading_deg == 270
    assert dlon < -5e-4
    assert abs(dlat) < 2e-4


def test_gps_heading_follows_the_state_every_tick():
    """The rudder's turn under ``man_overboard`` reaches the GPS on every tick.

    This checks the GPS heading rather than the track: ``man_overboard`` cuts
    the speed by 1 knot a tick, so the ship stops within about 15 ticks and
    the distance it covers while turning is below the GPS position noise.
    """
    random.seed(3)
    sim = MaritimeSimulator(_VM())
    sim.setup()
    sim.load_scenario("autopilot_cruise")
    for _ in range(30):
        sim.tick()
    sim.load_scenario("man_overboard")
    gps = sim.vm.peripherals["gps0"]
    for _ in range(50):
        sim.tick()
        assert gps.heading_deg == sim.state["heading_deg"]
