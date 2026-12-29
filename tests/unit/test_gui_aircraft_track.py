# SPDX-License-Identifier: MIT
"""The 3D aircraft view flies the track that the compass heading describes."""
from unittest.mock import MagicMock

import pytest

from eosim.gui.renderers.aircraft import AircraftRenderer


def fly(renderer, heading, frames=10):
    """Draw *frames* at *heading*; return the position after the last one."""
    for _ in range(frames):
        renderer.update(MagicMock(), {"heading_deg": heading, "airspeed_kts": 250.0})
    x, y, _ = renderer._trail[-1]
    return x, y


@pytest.mark.parametrize(
    "heading, direction", [(0, (0, 1)), (90, (1, 0)), (180, (0, -1)), (270, (-1, 0))]
)
def test_compass_headings(heading, direction):
    x, y = fly(AircraftRenderer(), heading)
    distance = 10 * 250.0 * 0.1 * 0.0001
    assert (x, y) == pytest.approx((direction[0] * distance, direction[1] * distance), abs=1e-9)


def test_a_turn_leaves_the_flown_track_where_it_was():
    renderer = AircraftRenderer()
    north = fly(renderer, 0, frames=100)
    after_turn = fly(renderer, 90, frames=1)
    step = 250.0 * 0.1 * 0.0001
    assert after_turn == pytest.approx((north[0] + step, north[1]), abs=1e-9)


def test_the_nose_points_along_the_track():
    ax = MagicMock()
    renderer = AircraftRenderer()
    renderer.update(ax, {"heading_deg": 90.0, "airspeed_kts": 250.0})
    xs, ys, _ = ax.plot.call_args_list[0].args  # fuselage, nose first
    assert xs[0] - xs[1] == pytest.approx(2.0)
    assert ys[0] - ys[1] == pytest.approx(0.0, abs=1e-9)
