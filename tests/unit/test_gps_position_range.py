# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""GPSModule keeps its position within the valid coordinate range."""

import random

import pytest

from eosim.engine.native.peripherals.sensors import GPSModule


def _fly(lat, lon, heading, ticks=2000, speed=300.0):
    random.seed(3)
    gps = GPSModule()
    gps.set_position(lat, lon)
    gps.speed_mps = speed
    gps.heading_deg = heading
    for _ in range(ticks):
        gps.simulate_tick()
        assert -90 <= gps.latitude <= 90
        assert -180 <= gps.longitude <= 180
    return gps


# 300 m/s for 20 s at the equator is 6 km, 0.0539 degrees.
@pytest.mark.parametrize("start, heading, end", [(179.98, 90, -179.9661), (-179.98, 270, 179.9661)])
def test_crossing_the_antimeridian_continues_on_the_other_side(start, heading, end):
    gps = _fly(0.0, start, heading)
    assert gps.longitude == pytest.approx(end, abs=1e-3)
    raw = gps.read_reg(0x04)
    signed = raw - (1 << 32) if raw & 0x80000000 else raw
    assert signed == int(gps.longitude * 1e7)


@pytest.mark.parametrize(
    "start, heading, end, away", [(89.98, 0, 89.9661, 180), (-89.98, 180, -89.9661, 0)]
)
def test_crossing_a_pole_comes_down_the_opposite_meridian(start, heading, end, away):
    gps = _fly(start, 30.0, heading)
    assert gps.latitude == pytest.approx(end, abs=1e-3)
    assert gps.longitude == pytest.approx(-150.0, abs=0.1)
    assert gps.heading_deg == away


def test_ordinary_track_is_unchanged():
    gps = _fly(37.0, -122.0, 0)
    assert gps.latitude == pytest.approx(37.0539, abs=1e-3)
    assert gps.longitude == pytest.approx(-122.0, abs=1e-3)
    assert gps.heading_deg == 0
