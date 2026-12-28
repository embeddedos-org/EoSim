# SPDX-License-Identifier: MIT
"""A loopback bridge must leave the process-wide rclpy context alone (#357)."""

import sys
import types

import pytest

from eosim.integrations.ros2 import ROS2Bridge


@pytest.fixture
def fake_rclpy(monkeypatch):
    """Stand-in for rclpy's global context; no ROS involved."""
    mod = types.ModuleType("rclpy")
    mod.up = False
    mod.init = lambda: setattr(mod, "up", True)
    mod.shutdown = lambda: setattr(mod, "up", False)
    mod.ok = lambda: mod.up
    mod.create_node = lambda name: types.SimpleNamespace(destroy_node=lambda: None)
    monkeypatch.setitem(sys.modules, "rclpy", mod)
    return mod


def test_loopback_disconnect_keeps_the_rclpy_bridge_alive(fake_rclpy):
    real, loop = ROS2Bridge("real"), ROS2Bridge("loop")
    assert real.connect(transport="rclpy") is True
    loop.connect(transport="loopback")
    loop.disconnect()
    assert fake_rclpy.ok() is True
    real.disconnect()
    assert fake_rclpy.ok() is False


def test_disconnecting_an_unconnected_bridge_keeps_rclpy_up(fake_rclpy):
    fake_rclpy.init()
    ROS2Bridge("never-connected").disconnect()
    assert fake_rclpy.ok() is True
