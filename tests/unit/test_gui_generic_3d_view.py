# SPDX-License-Identifier: MIT
"""A product whose domain has no renderer of its own gets the bar chart view.

A mock stands in for the matplotlib axes, so no display or matplotlib is needed.
"""
from unittest.mock import MagicMock

import pytest

from eosim.engine.native import VirtualMachine
from eosim.engine.native.simulators import SimulatorFactory
from eosim.gui.product_templates import PRODUCT_CATALOG
from eosim.gui.renderers import get_renderer


@pytest.mark.parametrize(
    "product", ["iot_sensor", "industrial_plc", "solar_inverter", "radar_system", "stem_kit"]
)
def test_state_values_are_charted(product):
    sim = SimulatorFactory.create(product, VirtualMachine(name=product, ram_mb=1))
    sim.tick()
    ax = MagicMock()

    renderer = get_renderer(PRODUCT_CATALOG[product].domain)
    renderer.setup(ax)
    renderer.update(ax, sim.get_state())

    ax.bar.assert_called_once()
    labels = ax.set_xticklabels.call_args.args[0]
    assert labels
    assert set(labels) <= set(sim.get_state())


def test_domain_with_a_renderer_keeps_it():
    assert get_renderer("weather").DOMAIN == "weather"
