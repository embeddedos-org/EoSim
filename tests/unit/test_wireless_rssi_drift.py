# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""WiFi, BLE, LoRa and RF RSSI noise is unbiased: it does not climb to the top clamp (#272).

Each tick adds zero-mean noise to RSSI and stores it as an integer. int()
truncates toward zero, which for a negative RSSI rounds every sample up, so
the walk drifted upward by about half a dB per tick and pinned at the
best-signal clamp. Averaged over many seeds, the change from the start must
stay near zero.
"""

import random

import pytest

from eosim.engine.native.peripherals.wireless import (
    BLEModule,
    LoRaModule,
    RFTransceiver,
    WiFiModule,
)

SEEDS = 100
TICKS = 100


def _wifi():
    d = WiFiModule()
    d.connect()
    return d


def _ble():
    d = BLEModule()
    d.connect_peer()
    return d


def _lora():
    d = LoRaModule()
    d.join_network()
    return d


def _rf():
    d = RFTransceiver()
    d.enabled = True
    return d


# Start values sit mid-range, so the clamps barely affect the mean over TICKS ticks.
@pytest.mark.parametrize(
    ("make", "start"),
    [(_wifi, -55), (_ble, -55), (_lora, -80), (_rf, -65)],
    ids=["wifi", "ble", "lora", "rf"],
)
def test_rssi_walk_has_no_upward_bias(make, start):
    shifts = []
    for seed in range(SEEDS):
        random.seed(seed)
        d = make()
        d.rssi = start
        for _ in range(TICKS):
            d.simulate_tick()
        shifts.append(d.rssi - start)
    mean_shift = sum(shifts) / len(shifts)
    # Unbiased noise: the mean of 100 seeds stays within a few dB of zero.
    # Truncation toward zero moved it by +34 to +50 dB.
    assert abs(mean_shift) < 3.0, mean_shift


def test_rssi_stays_an_integer_in_range():
    """Guard: RSSI is still a whole dBm value within each module's clamp (passes before the fix too)."""
    random.seed(1)
    devices = [(_wifi(), -90, -20), (_ble(), -90, -20), (_lora(), -130, -30), (_rf(), -120, -10)]
    for _ in range(500):
        for d, lo, hi in devices:
            d.simulate_tick()
            assert isinstance(d.rssi, int)
            assert lo <= d.rssi <= hi
