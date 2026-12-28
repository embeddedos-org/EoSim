# SPDX-License-Identifier: MIT
"""The domain view shows a panel only for a product that has those devices.

The widget-building methods are replaced, so the tests need no display.
"""
from unittest.mock import MagicMock

import pytest

from eosim.engine.native import VirtualMachine
from eosim.engine.native.simulators import SimulatorFactory
from eosim.gui.product_templates import PRODUCT_CATALOG

KINDS = ["automotive", "drone", "robot", "medical", "aircraft", "industrial", "generic"]


def shown_for(product):
    """Return the panels that were created and then updated for *product*."""
    pytest.importorskip("tkinter")
    from eosim.gui.tk_app import TkPeripheralPanel
    from eosim.gui.widgets.peripheral_panel import PeripheralPanel

    vm = VirtualMachine(name=product, ram_mb=1)
    sim = SimulatorFactory.create(product, vm)
    sim.tick()

    panel = TkPeripheralPanel.__new__(TkPeripheralPanel)
    panel._periph_panel = PeripheralPanel()
    panel._clear_domain_widgets = MagicMock()
    panel._motor_bars = []
    created, updated = [], []
    for kind in KINDS:
        setattr(panel, f"_create_{kind}_panel", lambda k=kind: created.append(k))
        setattr(panel, f"_update_{kind}", lambda *a, k=kind: updated.append(k))
    panel._create_drone_panel = lambda: (created.append("drone"), panel._motor_bars.append(0))

    panel.configure_for_product(vm, PRODUCT_CATALOG[product].domain)
    panel.update_from_state(sim.get_state(), vm)
    return created, updated


@pytest.mark.parametrize(
    "product, kind",
    [
        ("surgical_robot", "robot"),
        ("v2x_rsu", "generic"),
        ("android_auto", "generic"),
        # unchanged
        ("medical_monitor", "medical"),
        ("automotive_ecu", "automotive"),
        ("electric_scooter", "automotive"),
        ("robot_controller", "robot"),
        ("drone_controller", "drone"),
        ("fixed_wing", "aircraft"),
        ("industrial_plc", "industrial"),
        ("cubesat", "generic"),
    ],
)
def test_panel_matches_the_product(product, kind):
    assert shown_for(product) == ([kind], [kind])
