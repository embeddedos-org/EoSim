# SPDX-License-Identifier: MIT
"""The wind arrows of the 3D weather view follow the compass."""
from unittest.mock import MagicMock

import pytest

from eosim.gui.renderers.weather import WeatherRenderer


@pytest.mark.parametrize(
    "direction, towards",
    [(0, (0, -1)), (90, (-1, 0)), (180, (0, 1)), (270, (1, 0))],
    ids=["north wind", "east wind", "south wind", "west wind"],
)
def test_arrows_point_where_the_wind_goes(direction, towards):
    ax = MagicMock()
    WeatherRenderer().update(
        ax, {"wind_speed_mps": 20.0, "wind_direction_deg": direction, "cloud_cover_pct": 0}
    )
    assert ax.quiver.called
    for call in ax.quiver.call_args_list:
        dx, dy, dz = call.args[3:6]
        assert (dx, dy, dz) == pytest.approx((towards[0], towards[1], 0), abs=1e-9)
