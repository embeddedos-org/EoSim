# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Helper for the read-only text panels that are redrawn on every tick."""

import tkinter as tk


def replace_text(widget: tk.Text, content: str) -> None:
    """Replace a read-only text widget's content without moving the reader's view."""
    left, top = widget.xview()[0], widget.yview()[0]
    widget.configure(state=tk.NORMAL)
    widget.delete("1.0", tk.END)
    widget.insert("1.0", content)
    widget.xview_moveto(left)
    widget.yview_moveto(top)
    widget.configure(state=tk.DISABLED)
