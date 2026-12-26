# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""reset() returns a native simulator to the state setup() produces (#150).

reset() used to set ``self.state = {}`` and stop there. In 40 of the 52
simulator classes the next tick() read a state key and raised KeyError, so a
simulation reset through ``POST /api/v1/simulations/{name}/reset`` (documented
as "Reset simulation to initial state") or the GUI could not run again. The
rule now, for every class: after reset(), the simulator is as setup() left it,
peripherals included, and it ticks.
"""

import importlib
import inspect
import pkgutil
import random

import pytest

import eosim.engine.native.simulators as simulators_pkg


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _simulator_classes():
    found = {}
    for info in pkgutil.iter_modules(simulators_pkg.__path__):
        module = importlib.import_module(f"{simulators_pkg.__name__}.{info.name}")
        for name, obj in vars(module).items():
            if (
                inspect.isclass(obj)
                and name.endswith("Simulator")
                and obj.__module__ == module.__name__
            ):
                found[f"{info.name}.{name}"] = obj
    return found


CLASSES = _simulator_classes()


def test_every_simulator_module_is_covered():
    # The issue counted 51 classes; the BCI harness has been added since.
    assert len(CLASSES) >= 52


def _fresh(cls):
    sim = cls(FakeVM())
    sim.setup()
    return sim


@pytest.mark.parametrize("key", sorted(CLASSES))
def test_tick_after_reset_does_not_raise(key):
    random.seed(1)
    sim = _fresh(CLASSES[key])
    scenarios = list(getattr(sim, "SCENARIOS", {}))
    if scenarios:
        sim.load_scenario(scenarios[0])
    for _ in range(5):
        sim.tick()

    sim.reset()
    sim.tick()

    assert sim.tick_count == 1


@pytest.mark.parametrize("key", sorted(CLASSES))
def test_reset_restores_the_setup_state(key):
    random.seed(1)
    cls = CLASSES[key]
    sim = _fresh(cls)
    scenarios = list(getattr(sim, "SCENARIOS", {}))
    if scenarios:
        sim.load_scenario(scenarios[-1])
    for _ in range(5):
        sim.tick()

    sim.reset()
    fresh = _fresh(cls)

    assert sim.tick_count == 0
    assert sim.get_state().keys() == fresh.get_state().keys()
    assert sim.vm.peripherals.keys() == fresh.vm.peripherals.keys()
    if hasattr(sim, "scenario"):
        assert sim.scenario == ""


def test_robot_reset_drops_a_servo_target_written_before_it():
    """Comment on #150: a target written through the servo register survived
    reset(), and the arm then travelled toward it at 0.6 deg a tick."""
    from eosim.engine.native.simulators.robot import RobotSimulator

    sim = _fresh(RobotSimulator)
    servo = sim.vm.peripherals["servo0"]
    servo.write_reg(0, 12000)        # channel 0 -> 120.0 deg

    sim.reset()
    servo = sim.vm.peripherals["servo0"]
    for _ in range(50):
        sim.tick()

    assert servo.targets == servo.positions
    assert sim.state["joint_angles"][0] == 90.0
