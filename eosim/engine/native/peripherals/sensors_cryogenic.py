# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Cryogenic sensors — millikelvin-stage thermometer."""

from eosim.engine.native.peripherals.sensors import SensorBase


class CryoThermometer(SensorBase):
    """Thermometer for a cryostat's cold stage.

    TemperatureSensor counts hundredths of a degree Celsius, which cannot carry
    a millikelvin reading, so this one has its own unit. Registers:

    0x00  temperature in microkelvin, unsigned 32-bit (saturates at 4294.967295 K)
    0x08  enable, bit 0
    """

    def __init__(self, name="cryo0", base_addr=0x40120600, temperature_mk=0.0):
        super().__init__(name, base_addr)
        self.temperature_mk = temperature_mk

    def set_value(self, temperature_mk):
        self.temperature_mk = max(0.0, temperature_mk)

    def read_reg(self, offset):
        if offset == 0x00:
            return min(0xFFFFFFFF, round(self.temperature_mk * 1000))
        if offset == 0x08:
            return int(self.enabled)
        return 0

    def write_reg(self, offset, val):
        if offset == 0x08:
            self.enabled = bool(val & 1)
