# SPDX-License-Identifier: MIT
"""Reset clears the 3D view of the simulator window."""
from unittest.mock import MagicMock

import pytest

WIDGETS = [
    "_build_panel", "periph_panel", "viewer_3d", "gpio_panel", "cpu_panel", "uart_terminal",
    "memory_view", "_toolbar_product_var", "_scenario_combo", "_btn_build", "_btn_pause",
    "_btn_step", "_btn_stop", "_btn_reset", "_btn_load_scenario", "_status_arch",
    "_status_product", "_status_mode", "_status_cycles", "_status_elapsed", "_schedule_update",
]


@pytest.fixture
def window():
    """The simulator window with mocks for its widgets, so no display is needed."""
    pytest.importorskip("tkinter")
    from eosim.gui.simulator_app import SimulatorApp
    from eosim.gui.tk_app import TkSimulatorApp

    win = TkSimulatorApp.__new__(TkSimulatorApp)
    win._app = SimulatorApp()
    win._running = win._paused = False
    for name in WIDGETS:
        setattr(win, name, MagicMock())
    win._build_panel.get_selected_product_name.return_value = "iot_sensor"
    win._build_panel.get_build_config.return_value = {"arch": "arm", "ram_mb": 1}
    return win


def test_reset_clears_the_3d_view(window):
    window._on_build()
    window._on_reset()
    window.viewer_3d.reset.assert_called_once_with()
