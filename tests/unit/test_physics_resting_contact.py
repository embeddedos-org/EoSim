# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""PhysicsEngine does not count resting contact as a collision (#274)."""

import random

from eosim.engine.native.peripherals.sensors_gaming import PhysicsEngine
from eosim.engine.native.simulators.gaming import GamingSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def test_body_at_rest_on_the_ground_stays_at_rest():
    p = PhysicsEngine()
    for _ in range(3000):
        p.simulate_tick()
    assert p.collision_count == 0
    assert p.read_reg(0x18) == 0
    assert p.position[2] == 0
    assert p.velocity[2] == 0


def test_dropped_body_bounces_then_comes_to_rest():
    p = PhysicsEngine()
    p.set_position(0.0, 0.0, 1.0)
    for _ in range(3000):
        p.simulate_tick()
    bounces = p.collision_count
    assert bounces >= 1
    assert p.velocity[2] == 0
    for _ in range(1000):
        p.simulate_tick()
    assert p.collision_count == bounces


def test_first_impact_from_a_drop_is_counted_and_bounces():
    """Guard: a real impact still bounces at 0.6 restitution and counts once."""
    p = PhysicsEngine()
    p.set_position(0.0, 0.0, 1.0)
    while p.collision_count == 0:
        p.simulate_tick()
    assert p.position[2] == 0
    assert p.velocity[2] > 2.0


def test_idle_game_world_keeps_its_frame_rate():
    random.seed(1)
    s = GamingSimulator(FakeVM())
    s.setup()
    for _ in range(1000):
        s.tick()
    assert s.state["collision_count"] == 0
    assert s.state["fps"] > 50
