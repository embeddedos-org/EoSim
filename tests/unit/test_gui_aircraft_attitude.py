# SPDX-License-Identifier: MIT
"""The 3D aircraft model shows pitch, roll and gear, the right way round."""
from unittest.mock import MagicMock

import pytest

from eosim.gui.renderers.aircraft import AircraftRenderer


def draw(**state):
    """Draw one frame; return the plotted lines and the height of the view."""
    ax = MagicMock()
    AircraftRenderer().update(ax, {"altitude_ft": 8000, **state})
    low, high = ax.set_zlim.call_args.args
    return [call.args for call in ax.plot.call_args_list], high - low


def test_positive_pitch_draws_the_nose_up():
    lines, span = draw(pitch_deg=20)
    nose, tail = lines[0][2]
    assert nose > tail
    # sin(20 deg) of a 2-unit fuselage in a view that is 6 units wide
    assert (nose - tail) / span == pytest.approx(0.684 / 6, abs=0.001)


def test_negative_pitch_draws_the_nose_down():
    nose, tail = draw(pitch_deg=-20)[0][0][2]
    assert nose < tail


def test_roll_to_the_right_lowers_the_right_wing():
    lines, span = draw(roll_deg=30)
    (nose_x, tail_x), (nose_y, tail_y), _ = lines[0]
    # Distance of each wing tip to the right of the nose-to-tail line.
    offsets = [
        x * (nose_y - tail_y) - y * (nose_x - tail_x) for x, y in zip(lines[1][0], lines[1][1])
    ]
    right = lines[1][2][offsets.index(max(offsets))]
    left = lines[1][2][offsets.index(min(offsets))]
    assert (left - right) / span == pytest.approx(1.2 / 6, abs=0.001)


def test_gear_hangs_visibly_below_the_fuselage():
    lines, span = draw(gear_down=True)
    top, bottom = lines[4][2]
    assert (top - bottom) / span == pytest.approx(0.3 / 6, abs=0.001)


def test_model_is_scaled_to_the_view_near_the_ground():
    lines, span = draw(altitude_ft=0, pitch_deg=10)
    nose, tail = lines[0][2]
    assert span == 5000
    assert (nose - tail) / span == pytest.approx(0.3473 / 6, abs=0.001)
