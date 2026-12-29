# SPDX-License-Identifier: MIT
"""Reset puts the CPU panel back to the text it is built with.

The Tk widgets are replaced by labels that only remember their text, so this
test needs no display.
"""
from unittest.mock import MagicMock, patch

import pytest


class FakeLabel:
    def __init__(self, parent=None, text="", **options):
        self.text = text

    def configure(self, text=None, **options):
        if text is not None:
            self.text = text

    def grid(self, **options):
        pass

    pack = grid

    def after(self, ms, callback):
        pass


@pytest.fixture
def panel():
    pytest.importorskip("tkinter")
    from eosim.gui.widgets import cpu_panel

    with patch.object(cpu_panel, "ttk", MagicMock(Label=FakeLabel)), patch.object(
        cpu_panel.tk, "Label", FakeLabel
    ):
        panel = cpu_panel.CPUPanel.__new__(cpu_panel.CPUPanel)
        panel._reg_labels = []
        panel._flag_labels = {}
        panel._build()
    panel._prev_regs = [0] * 16
    panel._prev_pc = panel._prev_sp = panel._prev_lr = panel._prev_cpsr = 0
    return panel


def test_reset_keeps_the_register_names(panel):
    as_built = [label.text for label in panel._reg_labels]
    assert as_built[0].startswith("R0") and as_built[15].startswith("R15")

    panel.update_state({"regs": list(range(1, 17)), "pc": 4, "sp": 8, "cycles": 1})
    assert [label.text for label in panel._reg_labels] != as_built

    panel.reset()
    assert [label.text for label in panel._reg_labels] == as_built
