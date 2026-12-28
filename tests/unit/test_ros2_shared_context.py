# SPDX-License-Identifier: MIT
"""Bridges share rclpy's one context per process with each other and the host."""

import sys
import types

import pytest

from eosim.integrations.ros2 import ROS2Bridge


@pytest.fixture
def rclpy(monkeypatch):
    """Stand-in with rclpy's rules: init() once, shutdown() only when up."""
    mod = types.ModuleType("rclpy")
    mod.up, mod.fail_node = False, False

    def init():
        if mod.up:
            raise RuntimeError("Context.init() must only be called once")
        mod.up = True

    def shutdown():
        if not mod.up:
            raise RuntimeError("Context must be initialized before it can be shutdown")
        mod.up = False

    def create_node(name):
        if mod.fail_node or not mod.up:
            raise RuntimeError("cannot create node")
        return types.SimpleNamespace(destroy_node=lambda: None)

    mod.init, mod.shutdown, mod.create_node = init, shutdown, create_node
    mod.ok = lambda: mod.up
    monkeypatch.setitem(sys.modules, "rclpy", mod)
    return mod


def test_two_bridges_connect_and_the_last_one_shuts_down(rclpy):
    a, b = ROS2Bridge("a"), ROS2Bridge("b")
    assert a.connect() is True
    assert b.connect() is True
    a.disconnect()
    assert rclpy.ok() is True, "b is still using the context"
    a.disconnect()  # a second call must not count twice
    assert rclpy.ok() is True
    b.disconnect()
    assert rclpy.ok() is False


def test_a_context_the_host_started_is_used_and_left_running(rclpy):
    rclpy.init()
    bridge = ROS2Bridge()
    assert bridge.connect() is True
    bridge.disconnect()
    assert rclpy.ok() is True


def test_a_failed_connect_leaves_no_context_behind(rclpy):
    rclpy.fail_node = True
    assert ROS2Bridge().connect() is False
    assert rclpy.ok() is False
    rclpy.fail_node = False
    bridge = ROS2Bridge()
    assert bridge.connect() is True
    bridge.disconnect()
    assert rclpy.ok() is False
