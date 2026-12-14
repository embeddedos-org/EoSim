# SPDX-License-Identifier: MIT
"""Regression test: the barometric sensor above 44330 m, the formula's zero-pressure height.

``PressureSensor.set_altitude()`` computed ``101.325 * (1 - h / 44330) ** 5.255``.
Above 44330 m the base is negative, so the pressure became a complex number and
every register read raised TypeError. The launch vehicle's ``liftoff`` passes
that height after about 1170 ticks. Near zero pressure the tick noise also made
the pressure negative, and the altitude computed from it complex.
"""

import random

import pytest

from eosim.engine.native.peripherals import sensors as sens
from eosim.engine.native.simulators.launch_vehicle import LaunchVehicleSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _read_all(p):
    return [p.io_handler("read32", p.base + off, 0) for off in (0x00, 0x04)]


@pytest.mark.parametrize("alt_m", [44330.0, 44331.0, 50000.0, 100000.0, 400000.0])
def test_set_altitude_above_ceiling_reads_zero_pressure(alt_m):
    p = sens.PressureSensor()
    p.set_altitude(alt_m)
    assert isinstance(p.pressure_kpa, float)
    assert p.pressure_kpa == 0.0
    assert p.read_reg(0x00) == 0
    assert p.read_reg(0x04) == int(alt_m * 100)


@pytest.mark.parametrize("seed", range(50))
def test_ticks_near_zero_pressure_stay_real(seed):
    random.seed(seed)
    p = sens.PressureSensor()
    p.set_value(0.002)  # a real, near-zero pressure (about 40 km up)
    for _ in range(100):
        p.simulate_tick()
        assert isinstance(p.pressure_kpa, float) and p.pressure_kpa >= 0.0
        assert isinstance(p.altitude_m, float) and p.altitude_m <= 44330.0
        _read_all(p)


@pytest.mark.parametrize("alt_m", [0.0, 1000.0, 10000.0, 30000.0])
def test_below_ceiling_unchanged(alt_m):
    p = sens.PressureSensor()
    p.set_altitude(alt_m)
    assert p.pressure_kpa == 101.325 * (1 - alt_m / 44330) ** 5.255


@pytest.mark.parametrize("seed", range(20))
def test_launch_vehicle_liftoff_pressure_readable_past_ceiling(seed):
    random.seed(seed)
    sim = LaunchVehicleSimulator(FakeVM())
    sim.setup()
    sim.load_scenario("liftoff")
    baro = sim.vm.peripherals["pressure0"]
    for _ in range(1500):
        sim.tick()
        pressure_reg, altitude_reg = _read_all(baro)
        assert isinstance(baro.pressure_kpa, float) and baro.pressure_kpa >= 0.0
    assert sim.state["altitude_km"] > 44.33
    assert pressure_reg == 0
    assert altitude_reg == int(sim.state["altitude_km"] * 1000 * 100)
