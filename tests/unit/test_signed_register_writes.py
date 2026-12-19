# SPDX-License-Identifier: MIT
"""Signed registers decode a negative value written over the bus.

The memory bus carries 32-bit words, so firmware that stores a negative
int32 (an angle in hundredths of a degree, a power in dBm) delivers its
two's-complement bit pattern: -90.00 degrees arrives as 0xFFFFDCD8. The
read side of these registers encodes negative values that way; the write
side has to decode them the same way instead of reading a huge positive
number and clamping it to the positive limit.
"""

import pytest

from eosim.engine.native import VirtualMachine
from eosim.engine.native.peripherals.actuators import SteeringActuator
from eosim.engine.native.peripherals.actuators_aerodynamics import AeroActuator
from eosim.engine.native.peripherals.wireless import RFTransceiver

MASK32 = 0xFFFFFFFF


def u32(value: int) -> int:
    return value & MASK32


@pytest.mark.parametrize(
    ("hundredths", "expected_deg"),
    [
        (-9000, -90.0),
        (-1, -0.01),
        (-54000, -540.0),
        (-100000, -540.0),  # below the end stop: clamped, not wrapped
        (9000, 90.0),
        (0, 0.0),
    ],
)
def test_steering_target_from_bus_word(hundredths, expected_deg):
    s = SteeringActuator()
    s.io_handler("write32", s.base, u32(hundredths))
    assert s.target_angle == pytest.approx(expected_deg)


@pytest.mark.parametrize(
    ("hundredths", "expected_deg"),
    [
        (-1500, -15.0),
        (-4500, -45.0),
        (-9000, -45.0),
        (2000, 20.0),
    ],
)
def test_flap_target_from_bus_word(hundredths, expected_deg):
    a = AeroActuator()
    a.io_handler("write32", a.base, u32(hundredths))
    assert a.target_flap_deg == pytest.approx(expected_deg)


def test_negative_writes_still_accepted_from_python():
    # Simulators and tests call write_reg with a plain negative int.
    s = SteeringActuator()
    s.write_reg(0x00, -100000)
    assert s.target_angle == -540.0
    a = AeroActuator()
    a.write_reg(0x00, -1500)
    assert a.target_flap_deg == pytest.approx(-15.0)


def test_steering_left_turn_through_vm_bus_reads_back():
    vm = VirtualMachine(ram_mb=1)
    steering = SteeringActuator("steering", 0x40200800)
    vm.add_peripheral("steering", steering)

    vm.bus.write32(0x40200800, u32(-1000))  # -10.00 degrees
    for _ in range(3):
        steering.simulate_tick()

    assert steering.angle_deg == pytest.approx(-10.0)
    assert vm.bus.read32(0x40200800) == u32(-1000)


@pytest.mark.parametrize(
    ("dbm", "expected"),
    [(-10, -10), (-20, -20), (-50, -20), (0, 0), (14, 14), (50, 30)],
)
def test_rf_tx_power_from_bus_word(dbm, expected):
    rf = RFTransceiver()
    rf.io_handler("write32", rf.base + 0x08, u32(dbm))
    assert rf.tx_power_dbm == expected
    # Read back as the same 32-bit word, like the RSSI register next to it.
    assert rf.io_handler("read32", rf.base + 0x08, 0) == u32(expected)
