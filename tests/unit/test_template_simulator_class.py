# SPDX-License-Identifier: MIT
"""A template's simulator_class is the simulator that the product really runs."""
import pytest

from eosim.engine.native import VirtualMachine
from eosim.engine.native.simulators import SimulatorFactory
from eosim.gui.product_templates import PRODUCT_CATALOG
from eosim.gui.widgets.build_panel import BuildPanel


@pytest.mark.parametrize("product", sorted(PRODUCT_CATALOG))
def test_template_names_the_simulator_that_runs(product):
    sim = SimulatorFactory.create(product, VirtualMachine(name=product, ram_mb=1))
    assert PRODUCT_CATALOG[product].simulator_class == type(sim).__name__


def test_build_config_reports_it():
    panel = BuildPanel()
    panel.select_product("submarine")
    assert panel.get_build_config()["simulator_class"] == "SubmarineSimulator"
