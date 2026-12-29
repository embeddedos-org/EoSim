# SPDX-License-Identifier: MIT
"""The consumer 3D view charts the values that the product really has."""
from unittest.mock import MagicMock

import pytest

from eosim.engine.native import VirtualMachine
from eosim.engine.native.simulators import SimulatorFactory
from eosim.gui.renderers import get_renderer


def charted(state):
    ax = MagicMock()
    get_renderer("consumer").update(ax, state)
    if not ax.bar.called:
        return {}
    return dict(zip(ax.set_xticklabels.call_args.args[0], ax.bar.call_args.args[1]))


@pytest.mark.parametrize("product", ["smart_home_hub", "wearable_device", "iphone", "apple_watch"])
def test_products_without_media_values_get_a_chart(product):
    sim = SimulatorFactory.create(product, VirtualMachine(name=product, ram_mb=1))
    sim.tick()
    state = sim.get_state()
    bars = charted(state)
    assert bars
    assert all(state[name] == value for name, value in bars.items())


def test_media_values_come_first_and_only_once():
    bars = charted({"uptime_s": 7, "volume_pct": 40, "channel": 3, "playing": True, "codec": "h264"})
    assert list(bars.items()) == [("channel", 3), ("volume_pct", 40), ("uptime_s", 7)]


def test_chart_is_limited_to_twelve_bars():
    assert len(charted({f"value_{i}": i for i in range(30)})) == 12
