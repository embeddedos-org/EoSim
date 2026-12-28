# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""HapticDriver's remaining-time register ends at zero."""

import pytest

from eosim.engine.native.peripherals.actuators import HapticDriver


@pytest.mark.parametrize("duration_ms, ticks", [(1, 1), (10, 1), (25, 3), (30, 3), (101, 11)])
def test_pulse_ends_at_zero(duration_ms, ticks):
    h = HapticDriver()
    h.write_reg(0x00, 200)
    h.write_reg(0x08, duration_ms)
    for _ in range(ticks - 1):
        h.simulate_tick()
        assert h.read_reg(0x00) == 200
        assert h.read_reg(0x04) > 0
    h.simulate_tick()
    assert h.read_reg(0x00) == 0
    assert h.read_reg(0x04) == 0
    h.simulate_tick()
    assert h.read_reg(0x04) == 0
