# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests for #305: each AVR platform must name its part's core family.

The ATmega328P has 32 KiB of flash and is an avr5 part (GCC's avr5 list
includes atmega328p; QEMU's ATmega328 MCU uses the avr5 CPU type). avr6 is
for parts with more than 128 KiB of flash and a 3-byte PC, such as the
ATmega2560. atmega328p named avr6.
"""

from pathlib import Path

import pytest

from eosim.core.registry import PlatformRegistry

PLATFORMS = Path(__file__).resolve().parents[2] / "eosim" / "platforms"


@pytest.fixture(scope="module")
def registry():
    return PlatformRegistry(str(PLATFORMS))


def test_atmega328p_uses_avr5(registry):
    assert registry.get("atmega328p").qemu.cpu == "avr5"


def test_atmega2560_keeps_avr6(registry):
    """Guard: the ATmega2560 (256 KiB flash) is an avr6 part and stays so."""
    assert registry.get("atmega2560").qemu.cpu == "avr6"
