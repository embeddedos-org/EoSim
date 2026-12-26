# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Mining / extraction simulator.

Pure Python, cross-platform (Linux/Windows/macOS). No OS-specific dependencies.
"""

import random


class MiningSimulator:
    PRODUCT_TYPE = "mining"
    DISPLAY_NAME = "Mining / Extraction"
    SCENARIOS = {
        "drilling_operation": {"description": "Rotary drill bit operation at depth"},
        "ventilation_control": {"description": "Mine ventilation fan speed control"},
        "gas_detection": {"description": "Methane/CO gas detection and alarm"},
        "conveyor_run": {"speed_mps": 2.5, "description": "Ore conveyor belt operation"},
        "blast_sequence": {"description": "Controlled blasting sequence"},
    }

    GAS_ALARM_PPM = 25
    # The level the mine air settles at with no gas event, and how much of
    # the distance to it is closed each tick. Without this the level was an
    # unbounded random walk from 5 ppm, which crosses the alarm threshold on
    # its own in a long enough run; with a trip that latches, every long run
    # would end tripped with no gas event in it.
    GAS_BASELINE_PPM = 5.0
    GAS_SETTLE_PER_TICK = 0.02

    def __init__(self, vm):
        self.vm = vm
        self.tick_count = 0
        self.state = {}
        self.scenario = ""
        self._scenario_step = 0
        # The gas trip. Kept on the instance, not in the state dict: setup()
        # rebuilds that dict, and the trip has to outlive it. Only reset()
        # clears it.
        self._gas_tripped = False

    def setup(self):
        from eosim.engine.native.peripherals.actuators import MotorController
        from eosim.engine.native.peripherals.composites import WatchdogTimer
        from eosim.engine.native.peripherals.sensors import TemperatureSensor

        self.vm.add_peripheral("temp0", TemperatureSensor("temp0", 0x40100010, 10, 60))
        self.vm.add_peripheral("motor0", MotorController("motor0", 0x40200000))
        self.vm.add_peripheral("wdt0", WatchdogTimer("wdt0", 0x40500200))
        self.state = {
            "drill_depth_m": 0,
            "drill_rpm": 0,
            "gas_level_ppm": 5.0,
            "ventilation_cfm": 5000,
            "conveyor_speed_mps": 0,
            "temperature_c": 25.0,
            "ore_tons": 0,
            "alarm_active": False,
            "gas_trip": False,
            "scenario": "",
        }
        if self._gas_tripped:
            self._trip()

    def load_scenario(self, name):
        if name in self.SCENARIOS:
            self.scenario = name
            self._scenario_step = 0
            self.state["scenario"] = name

    def _trip(self):
        """Latch the gas trip: drill and conveyor stopped.

        alarm_active follows the gas level, tick by tick, as before. The
        trip is what the alarm does: once the level has been above
        GAS_ALARM_PPM the machines stay off until reset(), through setup()
        as well, whatever the level does afterwards and whatever scenario
        is loaded (#151). Ventilation is not changed: the model has no
        rule for it.
        """
        self._gas_tripped = True
        self.state["gas_trip"] = True
        self.state["drill_rpm"] = 0
        self.state["conveyor_speed_mps"] = 0

    def tick(self):
        self.tick_count += 1
        for name, dev in self.vm.peripherals.items():
            if hasattr(dev, "simulate_tick"):
                dev.simulate_tick()
        depth_before = self.state["drill_depth_m"]
        self._apply_scenario()
        self.state["gas_level_ppm"] += self.GAS_SETTLE_PER_TICK * (
            self.GAS_BASELINE_PPM - self.state["gas_level_ppm"]
        )
        self.state["gas_level_ppm"] += random.gauss(0, 0.5)
        self.state["gas_level_ppm"] = max(0, min(100, self.state["gas_level_ppm"]))
        self.state["alarm_active"] = self.state["gas_level_ppm"] > self.GAS_ALARM_PPM
        if self.state["alarm_active"] or self._gas_tripped:
            # Before the ore is counted, and with the depth the scenario
            # added this tick taken back: the tick the alarm comes on in
            # moves no ore and drills nothing.
            if not self._gas_tripped:
                self.state["drill_depth_m"] = depth_before
            self._trip()
        self.state["temperature_c"] += random.gauss(0, 0.1)
        if self.state["conveyor_speed_mps"] > 0:
            self.state["ore_tons"] += self.state["conveyor_speed_mps"] * 0.01

    def _apply_scenario(self):
        if not self.scenario:
            return
        if self._gas_tripped and self.scenario in (
            "drilling_operation",
            "conveyor_run",
            "blast_sequence",
        ):
            # A tripped mine does not drill, run the conveyor or blast. The
            # scenario is recorded in the state and its step still counts,
            # so the state says what was asked for; it drives nothing.
            self._scenario_step += 1
            return
        if self.scenario == "drilling_operation":
            self.state["drill_rpm"] = 120
            self.state["drill_depth_m"] += 0.01
        elif self.scenario == "ventilation_control":
            self.state["ventilation_cfm"] = 8000 + random.gauss(0, 200)
        elif self.scenario == "gas_detection":
            self.state["gas_level_ppm"] = 30 + random.gauss(0, 5)
        elif self.scenario == "conveyor_run":
            self.state["conveyor_speed_mps"] = 2.5
        elif self.scenario == "blast_sequence":
            if self._scenario_step == 10:
                self.state["gas_level_ppm"] += 20
            self.state["drill_rpm"] = 0
        self._scenario_step += 1

    def get_state(self) -> dict:
        return dict(self.state)

    def get_peripherals(self) -> dict:
        return dict(self.vm.peripherals)

    def get_status_text(self) -> str:
        scn = f" [{self.scenario}]" if self.scenario else ""
        return f"{self.DISPLAY_NAME} | Tick {self.tick_count}{scn}"

    def reset(self):
        self.tick_count = 0
        self.state = {}
        self.scenario = ""
        self._scenario_step = 0
        self._gas_tripped = False
        self.setup()  # back to the state setup() produces (#150)
