# SPDX-License-Identifier: MIT
"""Build & Run copes with a RAM field that holds no usable number."""
from unittest.mock import MagicMock

import pytest

from eosim.gui.widgets.build_panel import BuildPanel


def panel_with_ram(value):
    """A build panel for the IoT sensor (64 MB) whose RAM field reads *value*."""
    pytest.importorskip("tkinter")
    from eosim.gui.tk_app import TkBuildPanel

    panel = TkBuildPanel.__new__(TkBuildPanel)
    panel._build_panel = BuildPanel()
    panel._build_panel.select_product("iot_sensor")
    panel.ram_var = MagicMock()
    if isinstance(value, Exception):
        panel.ram_var.get.side_effect = value
    else:
        panel.ram_var.get.return_value = value
    return panel


def tcl_error():
    tkinter = pytest.importorskip("tkinter")
    return tkinter.TclError('expected floating-point number but got ""')


def test_empty_field_builds_with_the_product_size():
    panel = panel_with_ram(tcl_error())
    assert panel.get_build_config()["ram_mb"] == 64
    panel.ram_var.set.assert_called_once_with(64)


@pytest.mark.parametrize("value", [0, -1])
def test_size_below_one_builds_with_the_product_size(value):
    panel = panel_with_ram(value)
    assert panel.get_build_config()["ram_mb"] == 64
    panel.ram_var.set.assert_called_once_with(64)


def test_valid_size_is_used_as_typed():
    panel = panel_with_ram(32)
    assert panel.get_build_config()["ram_mb"] == 32
    panel.ram_var.set.assert_not_called()
