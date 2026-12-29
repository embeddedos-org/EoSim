# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""GPIO pin grid widget for EoSim simulation UI."""

import tkinter as tk
from tkinter import ttk


class GPIOPanel(ttk.LabelFrame):
    """Visual 32-pin GPIO display with clickable input toggles."""

    PIN_SIZE = 24  # largest pin; smaller when the panel has less room
    MIN_PIN_SIZE = 8
    COLS = 8
    ROWS = 4
    LEGEND_HEIGHT = 16

    def __init__(self, parent):
        super().__init__(parent, text="GPIO Pins (32)", padding=4)
        self._pin_rects = []
        self._pin_texts = []
        self._gpio_device = None
        self._build()

    def _build(self):
        canvas_w = self.COLS * (self.PIN_SIZE + 6) + 10
        canvas_h = self.ROWS * (self.PIN_SIZE + 14) + 10 + self.LEGEND_HEIGHT
        self.canvas = tk.Canvas(
            self,
            width=canvas_w,
            height=canvas_h,
            bg="#2d2d2d",
            highlightthickness=0,
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self._pin_rects = []
        self._pin_texts = []
        for pin in range(32):
            rect = self.canvas.create_rectangle(
                0,
                0,
                self.PIN_SIZE,
                self.PIN_SIZE,
                fill="#555555",
                outline="#888888",
                width=1,
            )
            label = self.canvas.create_text(
                0,
                0,
                text=str(pin),
                fill="#aaaaaa",
                font=("Consolas", 7),
            )
            self._pin_rects.append(rect)
            self._pin_texts.append(label)

            self.canvas.tag_bind(rect, "<Button-1>", lambda e, p=pin: self._on_pin_click(p))

        # Legend, in its own strip below the last row of pin numbers
        self._legend = self.canvas.create_text(
            8,
            0,
            anchor=tk.NW,
            fill="#888888",
            text="Green=HIGH  Gray=LOW  Click input pins to toggle",
            font=("", 7),
        )

        self._layout(canvas_w, canvas_h)
        self.canvas.bind("<Configure>", lambda e: self._layout(e.width, e.height))

    def _layout(self, width: int, height: int):
        """Place all pins and the legend inside a canvas of the given size."""
        step_x = min(self.PIN_SIZE + 6, (width - 10) // self.COLS)
        step_x = max(self.MIN_PIN_SIZE + 6, step_x)
        room_y = (height - 10 - self.LEGEND_HEIGHT) // self.ROWS - 14
        size = max(self.MIN_PIN_SIZE, min(self.PIN_SIZE, step_x - 6, room_y))
        for pin in range(32):
            row, col = divmod(pin, self.COLS)
            x = 8 + col * step_x + (step_x - 6 - size) // 2
            y = 8 + row * (size + 14)
            self.canvas.coords(self._pin_rects[pin], x, y, x + size, y + size)
            self.canvas.coords(self._pin_texts[pin], x + size // 2, y + size + 6)
        self.canvas.coords(self._legend, 8, self.ROWS * (size + 14) + 10)

    def set_gpio_device(self, gpio_device):
        self._gpio_device = gpio_device

    def _on_pin_click(self, pin: int):
        if not self._gpio_device:
            return
        direction = self._gpio_device.direction
        is_output = bool(direction & (1 << pin))
        if is_output:
            return
        current = bool(self._gpio_device.input_val & (1 << pin))
        self._gpio_device.set_input(pin, not current)
        self.update_display(self._gpio_device)

    def update_display(self, gpio_device):
        self._gpio_device = gpio_device
        direction = gpio_device.direction
        output_val = gpio_device.output_val
        input_val = gpio_device.input_val
        irq_pending = gpio_device.irq_pending

        for pin in range(32):
            is_output = bool(direction & (1 << pin))
            if is_output:
                value = bool(output_val & (1 << pin))
            else:
                value = bool(input_val & (1 << pin))

            has_irq = bool(irq_pending & (1 << pin))

            if value:
                fill = "#4ec9b0"
            else:
                fill = "#555555"

            outline = "#ff6b6b" if has_irq else "#888888"
            self.canvas.itemconfigure(self._pin_rects[pin], fill=fill, outline=outline)

            arrow = "\u2191" if is_output else "\u2193"
            self.canvas.itemconfigure(
                self._pin_texts[pin],
                text=f"{arrow}{pin}",
            )

    def reset(self):
        for pin in range(32):
            self.canvas.itemconfigure(self._pin_rects[pin], fill="#555555", outline="#888888")
            self.canvas.itemconfigure(self._pin_texts[pin], text=str(pin))
        self._gpio_device = None
