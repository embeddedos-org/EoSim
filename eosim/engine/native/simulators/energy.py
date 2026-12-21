# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Energy / Power system simulator. Pure Python, cross-platform. No OS-specific dependencies."""

import math
import random


class EnergySimulator:
    PRODUCT_TYPE = "energy"
    DISPLAY_NAME = "Energy System"

    SCENARIOS = {
        "mppt_tracking": {"description": "Solar MPPT algorithm tracking peak power"},
        "grid_sync": {"target_freq": 60.0, "description": "Synchronize inverter to grid frequency"},
        "charge_discharge": {"description": "Battery charge/discharge cycle"},
        "islanding": {"description": "Grid disconnect, operate in island mode"},
        "load_shedding": {"max_load_w": 2000, "description": "Shed non-critical loads"},
    }

    def __init__(self, vm):
        self.vm = vm
        self.tick_count = 0
        self.state = {}
        self.scenario = ""
        self._scenario_step = 0

    def setup(self):
        from eosim.engine.native.peripherals.actuators import RelayBank
        from eosim.engine.native.peripherals.buses import ModbusController
        from eosim.engine.native.peripherals.composites import BatteryManagement, RTCModule
        from eosim.engine.native.peripherals.sensors import (
            ADCChannel,
            CurrentSensor,
            TemperatureSensor,
        )

        self.vm.add_peripheral("solar_adc", ADCChannel("solar_adc", 0x40100600, 4))
        self.vm.add_peripheral("current0", CurrentSensor("current0", 0x40100700))
        self.vm.add_peripheral("temp0", TemperatureSensor("temp0", 0x40100000, -20, 80))
        self.vm.add_peripheral("relay0", RelayBank("relay0", 0x40200500))
        self.vm.add_peripheral("modbus0", ModbusController("modbus0", 0x40300200))
        self.vm.add_peripheral("bms0", BatteryManagement("bms0", 0x40500000, 16, 100000))
        self.vm.add_peripheral("rtc0", RTCModule("rtc0", 0x40500400))

        self.state = {
            "solar_power_w": 0,
            "grid_power_w": 0,
            "load_power_w": 500,
            "battery_soc": 60,
            "grid_frequency_hz": 60.0,
            "mode": "GRID_TIE",
            "mppt_voltage": 0,
            "island_mode": False,
            "scenario": "",
        }

    def _set_grid(self, present: bool):
        """The grid is there or it is not; mode and island_mode follow it.

        They used to be written by the islanding scenario alone, and nothing
        wrote them back: once islanded, the simulator reported ISLAND through
        every later scenario, grid_sync included (#171).
        """
        self.state["island_mode"] = not present
        self.state["mode"] = "GRID_TIE" if present else "ISLAND"
        if not present:
            self.state["grid_power_w"] = 0

    def load_scenario(self, name: str):
        if name not in self.SCENARIOS:
            return
        self.scenario = name
        self._scenario_step = 0
        self.state["scenario"] = name

        # Only two scenarios say anything about the grid: islanding takes it
        # away and grid_sync is the reconnection. The others leave it as it
        # is, so an islanded system stays islanded through, say, load
        # shedding until grid_sync brings the grid back.
        if name == "islanding":
            self._set_grid(False)
        elif name == "grid_sync":
            self._set_grid(True)

        if name == "load_shedding":
            self.state["load_power_w"] = 3000

    def tick(self):
        self.tick_count += 1
        for _, dev in self.vm.peripherals.items():
            if hasattr(dev, "simulate_tick"):
                dev.simulate_tick()

        hour_sim = (self.tick_count % 2400) / 100
        solar = max(0, 3000 * math.sin(math.pi * (hour_sim - 6) / 12)) if 6 <= hour_sim <= 18 else 0
        solar += random.gauss(0, 50)
        self.state["solar_power_w"] = round(max(0, solar), 0)
        self.state["grid_frequency_hz"] = 60.0 + random.gauss(0, 0.02)

        self._apply_scenario()

        bms = self.vm.peripherals.get("bms0")
        solar_adc = self.vm.peripherals.get("solar_adc")
        current = self.vm.peripherals.get("current0")
        modbus = self.vm.peripherals.get("modbus0")

        if solar_adc:
            solar_adc.set_voltage(0, int(solar * 0.1))

        if bms:
            surplus = solar - self.state["load_power_w"]
            if self.scenario == "charge_discharge":
                # The scenario's cycle (_apply_scenario) sets the direction.
                bms.current_ma = abs(surplus) * 0.2
            elif surplus > 0:
                bms.charging = True
                bms.current_ma = surplus * 0.2
            else:
                bms.charging = False
                bms.current_ma = abs(surplus) * 0.2
            self.state["battery_soc"] = round(bms.soc_percent, 1)

        if current:
            current.set_value(abs(solar - self.state["load_power_w"]) * 0.01, 240000)

        if modbus:
            modbus.registers[0] = int(self.state["solar_power_w"])
            modbus.registers[1] = int(self.state["battery_soc"] * 10)
            modbus.registers[2] = int(self.state["load_power_w"])

        self._scenario_step += 1

    def _apply_scenario(self):
        if not self.scenario:
            return
        if self.scenario == "mppt_tracking":
            solar = self.state["solar_power_w"]
            # The array's operating voltage cannot go below 0 V, even when noise exceeds it.
            self.state["mppt_voltage"] = round(max(0.0, solar * 0.12 + random.gauss(0, 0.5)), 1)

        elif self.scenario == "grid_sync":
            target = self.SCENARIOS["grid_sync"]["target_freq"]
            self.state["grid_frequency_hz"] = target + random.gauss(0, 0.01)

        elif self.scenario == "charge_discharge":
            cycle = self._scenario_step % 400
            bms = self.vm.peripherals.get("bms0")
            if bms:
                bms.charging = cycle < 200

        elif self.scenario == "load_shedding":
            max_load = self.SCENARIOS["load_shedding"]["max_load_w"]
            relay = self.vm.peripherals.get("relay0")
            if self.state["load_power_w"] > max_load and relay:
                relay.states[7] = False
                relay.states[6] = False
                self.state["load_power_w"] = max_load

    def get_state(self) -> dict:
        return dict(self.state)

    def get_peripherals(self) -> dict:
        return dict(self.vm.peripherals)

    def get_status_text(self) -> str:
        mode = self.state.get("mode", "GRID_TIE")
        soc = self.state.get("battery_soc", 0)
        return f"{self.DISPLAY_NAME} | {mode} | SOC {soc}% | Tick {self.tick_count}"

    def reset(self):
        self.tick_count = 0
        self.state = {}
        self.scenario = ""
