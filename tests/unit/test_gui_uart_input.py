# SPDX-License-Identifier: MIT
"""Text typed into the UART terminal reaches the simulated UART."""
from unittest.mock import MagicMock

import pytest

WIDGETS = [
    "_build_panel", "periph_panel", "viewer_3d", "gpio_panel", "cpu_panel", "uart_terminal",
    "memory_view", "_toolbar_product_var", "_scenario_combo", "_btn_build", "_btn_pause",
    "_btn_step", "_btn_stop", "_btn_reset", "_btn_load_scenario", "_status_arch",
    "_status_product", "_status_mode", "_status_cycles", "_status_elapsed", "_state_text",
    "_schedule_update",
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


def type_line(window, text):
    """Press Return in the real terminal widget code with *text* in its entry."""
    from eosim.gui.widgets.uart_terminal import UARTTerminal

    terminal = UARTTerminal.__new__(UARTTerminal)
    terminal.input_var = MagicMock()
    terminal.input_var.get.return_value = text
    terminal.set_inject_callback(window.uart_terminal.set_inject_callback.call_args.args[0])
    terminal._on_send()


def test_typed_line_is_received_by_the_uart(window):
    window._on_build()
    type_line(window, "help")
    uart = window._app.vm.peripherals["uart0"]
    assert bytes(uart.rx_buffer) == b"help\n"


def test_input_goes_to_the_vm_of_the_latest_build(window):
    window._on_build()
    first = window._app.vm.peripherals["uart0"]
    window._on_build()
    type_line(window, "x")
    assert first.rx_buffer == []
    assert bytes(window._app.vm.peripherals["uart0"].rx_buffer) == b"x\n"
