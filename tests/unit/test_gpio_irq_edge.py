# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""GPIODevice interrupts are raised by a change of the input level."""

from eosim.engine.native.peripherals import GPIODevice

PENDING = 0x0C


def _gpio(pin):
    gpio = GPIODevice()
    gpio.write_reg(0x08, 1 << pin)  # irq mask
    return gpio


def test_acknowledged_interrupt_stays_clear_while_the_level_holds():
    gpio = _gpio(3)
    gpio.set_input(3, True)
    assert gpio.read_reg(PENDING) == 1 << 3
    gpio.write_reg(PENDING, 1 << 3)
    for _ in range(5):
        gpio.set_input(3, True)
    assert gpio.read_reg(PENDING) == 0


def test_driving_a_low_pin_low_is_not_an_interrupt():
    gpio = _gpio(0)
    gpio.set_input(0, False)
    assert gpio.read_reg(PENDING) == 0


def test_both_edges_raise_the_interrupt():
    gpio = _gpio(7)
    for level in (True, False, True):
        gpio.set_input(7, level)
        assert gpio.read_reg(PENDING) == 1 << 7
        gpio.write_reg(PENDING, 1 << 7)


def test_change_on_another_pin_does_not_mark_this_one():
    gpio = _gpio(1)
    gpio.write_reg(0x08, 0b11)
    gpio.set_input(1, True)
    gpio.write_reg(PENDING, 0b11)
    gpio.set_input(0, True)
    gpio.set_input(1, True)
    assert gpio.read_reg(PENDING) == 0b01
