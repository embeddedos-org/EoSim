# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""InfusionPump stops its flow when occluded or disabled and counts what it delivers (#277)."""

import pytest

from eosim.engine.native.peripherals.actuators_physiology import InfusionPump


def _running_pump(rate_ml_hr=100.0, ticks=200):
    p = InfusionPump()
    p.enabled = True
    p.target_rate_ml_hr = rate_ml_hr
    for _ in range(ticks):
        p.simulate_tick()
    assert p.read_reg(0x00) > 9900
    return p


def test_occlusion_stops_flow():
    p = _running_pump()
    p.occlusion = True
    p.simulate_tick()
    assert p.read_reg(0x00) == 0


def test_disable_stops_flow():
    p = _running_pump()
    p.enabled = False
    p.simulate_tick()
    assert p.read_reg(0x00) == 0


def test_delivered_volume_counts_flow():
    # 100 ml/hr held for 3600 s (360000 ticks of 10 ms) is 100 ml; check 1 % of that.
    p = _running_pump(ticks=200)
    start = p.total_delivered_ml
    for _ in range(3600):
        p.simulate_tick()
    assert p.total_delivered_ml - start == pytest.approx(1.0, rel=1e-3)


def test_no_volume_delivered_while_occluded_or_disabled():
    p = _running_pump()
    p.occlusion = True
    for _ in range(100):
        p.simulate_tick()
    p.occlusion = False
    p.enabled = False
    delivered = p.total_delivered_ml
    for _ in range(100):
        p.simulate_tick()
    assert p.total_delivered_ml == delivered
    assert delivered > 0


def test_flow_ramps_toward_target():
    """Guard: an enabled pump still approaches its target rate (passes before the fix too)."""
    p = InfusionPump()
    p.enabled = True
    p.target_rate_ml_hr = 100.0
    p.simulate_tick()
    assert p.read_reg(0x00) == 1500  # 15 % of the gap, in 0.01 ml/hr
