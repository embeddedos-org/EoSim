# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Environmental sensor peripherals for EoSim simulation."""

import logging

from eosim.engine.native.peripherals.sensors import SensorBase

logger = logging.getLogger(__name__)


class HumiditySensor(SensorBase):
    """Dedicated humidity sensor (e.g., DHT22, SHT40)."""

    def __init__(self, name="humidity0", base_addr=0x40110000):
        super().__init__(name, base_addr)
        self.humidity_pct = 50.0

    def simulate_tick(self):
        super().simulate_tick()
        self._add_noise("humidity_pct", 0.1, 0, 100)

    def read_reg(self, offset):
        if offset == 0x00:
            return int(self.humidity_pct * 100) & 0xFFFFFFFF
        return 0


class SoilMoistureSensor(SensorBase):
    """Capacitive soil moisture sensor."""

    def __init__(self, name="soil0", base_addr=0x40110100):
        super().__init__(name, base_addr)
        self.moisture_pct = 40.0

    def simulate_tick(self):
        super().simulate_tick()
        self._add_noise("moisture_pct", 0.05, 0, 100)

    def read_reg(self, offset):
        if offset == 0x00:
            return int(self.moisture_pct * 100) & 0xFFFFFFFF
        return 0


class PHSensor(SensorBase):
    """pH measurement sensor."""

    def __init__(self, name="ph0", base_addr=0x40110200):
        super().__init__(name, base_addr)
        self.ph_value = 7.0

    def simulate_tick(self):
        super().simulate_tick()
        self._add_noise("ph_value", 0.01, 0, 14)

    def read_reg(self, offset):
        if offset == 0x00:
            return int(self.ph_value * 1000) & 0xFFFFFFFF
        return 0


class GasSensor(SensorBase):
    """Multi-gas sensor (CO2, O2, CH4, CO)."""

    def __init__(self, name="gas0", base_addr=0x40110300, gas_type="CO2"):
        super().__init__(name, base_addr)
        self.gas_type = gas_type
        self.concentration_ppm = 400 if gas_type == "CO2" else 0

    def simulate_tick(self):
        super().simulate_tick()
        self._add_noise("concentration_ppm", 1, 0)

    def read_reg(self, offset):
        if offset == 0x00:
            return int(self.concentration_ppm * 100) & 0xFFFFFFFF
        return 0


class WaterLevelSensor(SensorBase):
    """Ultrasonic/capacitive water level sensor."""

    def __init__(self, name="wlevel0", base_addr=0x40110400, max_level_cm=200):
        super().__init__(name, base_addr)
        self.level_cm = 100.0
        self.max_level_cm = max_level_cm

    def simulate_tick(self):
        super().simulate_tick()
        self._add_noise("level_cm", 0.1, 0, self.max_level_cm)

    def read_reg(self, offset):
        if offset == 0x00:
            return int(self.level_cm * 10) & 0xFFFFFFFF
        return 0


class UVSensor(SensorBase):
    """UV index sensor."""

    def __init__(self, name="uv0", base_addr=0x40110500):
        super().__init__(name, base_addr)
        self.uv_index = 3.0

    def simulate_tick(self):
        super().simulate_tick()
        self._add_noise("uv_index", 0.1, 0, 15)

    def read_reg(self, offset):
        if offset == 0x00:
            return int(self.uv_index * 100) & 0xFFFFFFFF
        return 0


class NoiseLevelSensor(SensorBase):
    """Sound pressure level / noise sensor."""

    def __init__(self, name="noise0", base_addr=0x40110600):
        super().__init__(name, base_addr)
        self.level_db = 40.0

    def simulate_tick(self):
        super().simulate_tick()
        self._add_noise("level_db", 0.5, 20, 140)

    def read_reg(self, offset):
        if offset == 0x00:
            return int(self.level_db * 100) & 0xFFFFFFFF
        return 0
