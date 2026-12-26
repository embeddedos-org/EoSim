# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""PumpController stops reporting flow and pressure once it is disabled (#276)."""

from eosim.engine.native.peripherals.actuators import PumpController


def _running_pump():
    p = PumpController()
    p.io_handler("write32", p.base + 0x04, 1)  # enable
    p.io_handler("write32", p.base + 0x00, 5000)  # 50.00 ml/min
    for _ in range(200):
        p.simulate_tick()
    assert p.read_reg(0x00) > 4900
    return p


def test_disable_stops_flow_and_pressure():
    p = _running_pump()
    p.io_handler("write32", p.base + 0x04, 0)  # disable
    p.simulate_tick()
    assert p.read_reg(0x00) == 0
    assert p.read_reg(0x04) == 0


def test_disabled_pump_delivers_nothing():
    """Guard: a disabled pump already added no volume (passes before the fix too)."""
    p = _running_pump()
    p.io_handler("write32", p.base + 0x04, 0)
    p.simulate_tick()
    delivered = p.read_reg(0x08)
    for _ in range(200):
        p.simulate_tick()
    assert p.read_reg(0x08) == delivered


def test_reenable_ramps_up_from_zero():
    p = _running_pump()
    p.io_handler("write32", p.base + 0x04, 0)
    p.simulate_tick()
    p.io_handler("write32", p.base + 0x04, 1)
    p.simulate_tick()
    assert p.read_reg(0x00) == 500  # one 10 % step of the 50 ml/min gap


def test_occluded_pump_keeps_occlusion_pressure_when_disabled():
    """Guard: an occlusion still reads 0 flow and 200 kPa, enabled or not (passes before the fix too)."""
    p = _running_pump()
    p.occlusion = True
    p.io_handler("write32", p.base + 0x04, 0)
    p.simulate_tick()
    assert p.read_reg(0x00) == 0
    assert p.read_reg(0x04) == 20000
