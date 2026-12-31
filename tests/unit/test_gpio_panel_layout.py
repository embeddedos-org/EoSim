# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""All 32 pins and the legend of the GPIO panel can be seen. Skipped without a display."""

import pytest

tk = pytest.importorskip("tkinter")


@pytest.fixture
def panel():
    from eosim.gui.widgets.gpio_panel import GPIOPanel

    try:
        root = tk.Tk()
    except tk.TclError as error:
        pytest.skip(f"no display: {error}")
    panel = GPIOPanel(root)  # shown, because a hidden window gets no resize events
    panel.pack()
    root.update()
    yield panel
    root.destroy()


def _resize(panel, width, height):
    """Give the canvas a size, as the panes of the simulator window do."""
    panel.canvas.pack_forget()
    panel.canvas.place(x=0, y=0, width=width, height=height)
    panel.update()
    assert (panel.canvas.winfo_width(), panel.canvas.winfo_height()) == (width, height)


def _legend_box(panel):
    canvas = panel.canvas
    (legend,) = [
        item
        for item in canvas.find_all()
        if canvas.type(item) == "text" and "HIGH" in canvas.itemcget(item, "text")
    ]
    return canvas.bbox(legend)


# 250 x 178 is the size the panel asks for. 320 x 128 is what the canvas had in
# the window that `eosim gui` opens (1200 x 750, macOS).
@pytest.mark.parametrize("size", [(250, 178), (320, 128)])
def test_all_pins_and_the_legend_are_inside_the_canvas(panel, size):
    _resize(panel, *size)
    items = panel._pin_rects + panel._pin_texts
    boxes = [panel.canvas.bbox(item) for item in items] + [_legend_box(panel)]
    assert min(box[0] for box in boxes) >= 0
    assert min(box[1] for box in boxes) >= 0
    assert max(box[2] for box in boxes) <= size[0]
    assert max(box[3] for box in boxes) <= size[1]


@pytest.mark.parametrize("size", [(250, 178), (320, 128)])
def test_legend_is_below_the_last_pin_numbers(panel, size):
    _resize(panel, *size)
    numbers_bottom = max(panel.canvas.bbox(item)[3] for item in panel._pin_texts)
    assert _legend_box(panel)[1] >= numbers_bottom


def test_pins_keep_their_size_and_place_when_there_is_room(panel):
    for size in [(250, 178), (600, 400)]:
        _resize(panel, *size)
        assert panel.canvas.coords(panel._pin_rects[0]) == [8, 8, 32, 32]
        assert panel.canvas.coords(panel._pin_rects[31]) == [218, 122, 242, 146]
