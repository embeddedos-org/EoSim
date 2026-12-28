# SPDX-License-Identifier: MIT
"""A new 3D view does not continue the previous run's track or waveform."""
from unittest.mock import MagicMock

import pytest

from eosim.gui.renderers import get_renderer, list_renderers

FLYING = {"altitude_ft": 9000, "airspeed_kts": 250, "heading_deg": 0}


def test_aircraft_starts_without_the_last_flights_trail():
    first = get_renderer("aerospace")
    for _ in range(20):
        first.update(MagicMock(), FLYING)
    assert len(first._trail) == 20

    second = get_renderer("aerospace")
    second.update(MagicMock(), {"altitude_ft": 0, "airspeed_kts": 0})
    assert second._trail == [(0.0, 0.0, 0)]


def test_vehicle_starts_at_the_origin():
    for _ in range(20):
        car = get_renderer("automotive")
        car.update(MagicMock(), {"speed_kmh": 100})
    assert car._pos_x == pytest.approx(100 / 3.6 * 0.1)


@pytest.mark.parametrize("domain", [*list_renderers(), "no-such-domain"])
def test_each_view_gets_its_own_renderer(domain):
    assert get_renderer(domain) is not get_renderer(domain)
    assert type(get_renderer(domain)) is type(get_renderer(domain))
