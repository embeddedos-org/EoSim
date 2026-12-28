# SPDX-License-Identifier: MIT
"""Whole numbers must be publishable in ROS float fields."""

import sys
import types

import pytest

from eosim.engine.native.simulators.rover import RoverSimulator
from eosim.integrations.ros2 import ROS2Bridge
from eosim.integrations.rover_ros2 import RoverTopicAdapter


class Msg:
    """Like a generated ROS message: a field only accepts its own type."""

    def __init__(self, **fields):
        self.__dict__.update(fields)

    def __setattr__(self, name, value):
        kind = type(getattr(self, name))
        assert isinstance(value, kind), "The '%s' field must be of type '%s'" % (
            name,
            kind.__name__,
        )
        self.__dict__[name] = value


def vector(*names):
    return Msg(**dict.fromkeys(names, 0.0))


def twist():
    return Msg(linear=vector("x", "y", "z"), angular=vector("x", "y", "z"))


def odometry():
    return Msg(
        header=Msg(stamp=Msg(sec=0, nanosec=0), frame_id=""),
        pose=Msg(pose=Msg(position=vector("x", "y", "z"), orientation=vector("x", "y", "z", "w"))),
        twist=Msg(twist=twist()),
    )


@pytest.fixture
def ros(monkeypatch):
    """A bridge on the rclpy path over stand-in modules, and what it published."""
    sent = []
    node = types.SimpleNamespace(
        create_subscription=lambda *a: None,
        create_publisher=lambda *a: types.SimpleNamespace(publish=sent.append),
        destroy_node=lambda: None,
    )
    modules = {
        "rclpy": {
            "init": lambda: None,
            "shutdown": lambda: None,
            "ok": lambda: True,
            "create_node": lambda name: node,
        },
        "geometry_msgs": {},
        "geometry_msgs.msg": {"Twist": twist},
        "nav_msgs": {},
        "nav_msgs.msg": {"Odometry": odometry},
    }
    for name, attrs in modules.items():
        mod = types.ModuleType(name)
        mod.__dict__.update(attrs)
        monkeypatch.setitem(sys.modules, name, mod)
    bridge = ROS2Bridge("int_fields")
    assert bridge.connect(transport="rclpy") is True
    yield bridge, sent
    bridge.disconnect()


def test_odometry_of_a_parked_rover_is_published(ros):
    bridge, sent = ros
    vm = types.SimpleNamespace(peripherals={})
    vm.add_peripheral = vm.peripherals.__setitem__
    rover = RoverSimulator(vm)
    rover.setup()
    RoverTopicAdapter(bridge, rover).publish_odometry()
    (msg,) = sent
    assert msg.twist.twist.linear.x == 0.0
    assert type(msg.twist.twist.linear.x) is float
    assert type(msg.header.stamp.sec) is int  # integer fields stay integers


def test_a_wrong_type_is_still_refused(ros):
    bridge, sent = ros
    with pytest.raises(AssertionError):
        bridge.publish("cmd_vel", "geometry_msgs/msg/Twist", {"linear": {"x": "fast"}})
    assert sent == []
