# SPDX-License-Identifier: MIT
"""The 3D car turns the way it is steered, and only while it moves."""
from unittest.mock import MagicMock

from eosim.gui.renderers.vehicle import VehicleRenderer


def drive(speed, steering, frames=20):
    renderer = VehicleRenderer()
    for _ in range(frames):
        renderer.update(MagicMock(), {"speed_kmh": speed, "steering_deg": steering})
    return renderer


def test_parked_car_does_not_turn():
    assert drive(speed=0, steering=30)._heading == 0.0


def test_steering_right_turns_the_car_right():
    # Seen from above with +X ahead, right is -Y.
    assert drive(speed=30, steering=15)._pos_y < 0


def test_steering_left_turns_the_car_left():
    assert drive(speed=30, steering=-15)._pos_y > 0


def test_straight_ahead():
    car = drive(speed=36, steering=0)
    assert car._pos_y == 0.0
    assert round(car._pos_x, 6) == 20.0  # 10 m/s for 2 s
