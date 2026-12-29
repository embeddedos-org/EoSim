# SPDX-License-Identifier: MIT
"""Redrawing a text panel keeps the lines that the user scrolled to in view."""
from unittest.mock import MagicMock

import pytest

from eosim.engine.native.memory import MemoryBus, MemoryRegion


class FakeText:
    """The part of tk.Text these panels use, with Tk's scrolling behaviour."""

    def __init__(self, height):
        self.height = height
        self.lines = [""]
        self.top = 0

    def configure(self, **options):
        pass

    def xview(self):
        return (0.0, 1.0)

    def xview_moveto(self, fraction):
        pass

    def yview(self):
        return (self.top / len(self.lines), min(1.0, (self.top + self.height) / len(self.lines)))

    def yview_moveto(self, fraction):
        last = max(0, len(self.lines) - self.height)
        self.top = min(last, round(fraction * len(self.lines)))

    def delete(self, start, end):
        self.lines = [""]
        self.top = 0

    def insert(self, index, text):
        self.lines = text.split("\n")


@pytest.fixture
def memory():
    pytest.importorskip("tkinter")
    from eosim.gui.widgets.memory_view import MemoryView

    view = MemoryView.__new__(MemoryView)
    view._bus = MemoryBus()
    view._bus.add_region(MemoryRegion("ram", 0x20000000, 4096))
    view.addr_var = MagicMock()
    view.addr_var.get.return_value = "0x20000000"
    view.hex_text = FakeText(height=8)
    view.refresh()
    return view


def test_memory_refresh_keeps_the_scroll_position(memory):
    assert len(memory.hex_text.lines) == 16
    memory.hex_text.yview_moveto(0.5)
    for _ in range(50):
        memory.refresh()
    assert memory.hex_text.top == 8


def test_going_to_an_address_shows_its_first_line(memory):
    memory.hex_text.yview_moveto(0.5)
    memory.addr_var.get.return_value = "0x20000100"
    memory._on_go()
    assert memory.hex_text.top == 0
    assert memory.hex_text.lines[0].startswith("20000100:")


def test_state_and_domain_text_keep_the_scroll_position():
    pytest.importorskip("tkinter")
    from eosim.gui.tk_app import TkPeripheralPanel, TkSimulatorApp

    state = {f"value_{i:02d}": i for i in range(40)}
    window = TkSimulatorApp.__new__(TkSimulatorApp)
    window._state_text = FakeText(height=8)
    panel = TkPeripheralPanel.__new__(TkPeripheralPanel)
    panel._generic_text = FakeText(height=10)
    for text, update in (
        (window._state_text, window._update_state_panel),
        (panel._generic_text, panel._update_generic),
    ):
        update(state)
        text.yview_moveto(0.5)
        update(state)
        assert text.top == 20
