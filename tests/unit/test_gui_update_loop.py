# SPDX-License-Identifier: MIT
"""The simulator window runs one update loop, whatever the user presses.

The window's 100 ms timer is replaced by a small fake clock and its widgets by
mocks, so these tests need no display.
"""
from unittest.mock import MagicMock

import pytest

WIDGETS = [
    "_build_panel", "periph_panel", "viewer_3d", "gpio_panel", "cpu_panel",
    "uart_terminal", "memory_view", "_toolbar_product_var", "_scenario_combo",
    "_btn_build", "_btn_pause", "_btn_step", "_btn_stop", "_btn_reset",
    "_btn_load_scenario", "_status_arch", "_status_product", "_status_mode",
    "_status_cycles", "_status_elapsed", "_update_all_panels",
]


class FakeTimer:
    """Tk's after()/after_cancel() on a clock the test moves forward."""

    def __init__(self):
        self.now = 0
        self.jobs = {}
        self.count = 0

    def after(self, ms, callback):
        self.count += 1
        job = f"after#{self.count}"
        self.jobs[job] = (self.now + ms, self.count, callback)
        return job

    def after_cancel(self, job):
        self.jobs.pop(job, None)

    def advance(self, ms):
        end = self.now + ms
        while self.jobs:
            job, (due, _, callback) = min(self.jobs.items(), key=lambda j: j[1][:2])
            if due > end:
                break
            del self.jobs[job]
            self.now = due
            callback()
        self.now = end


@pytest.fixture
def window():
    pytest.importorskip("tkinter")
    from eosim.gui.simulator_app import SimulatorApp
    from eosim.gui.tk_app import TkSimulatorApp

    win = TkSimulatorApp.__new__(TkSimulatorApp)
    win.timer = FakeTimer()
    win.after = win.timer.after
    win.after_cancel = win.timer.after_cancel
    win._app = SimulatorApp()
    win._running = win._paused = False
    win._start_time = win._elapsed = 0
    win._update_job = None
    for name in WIDGETS:
        setattr(win, name, MagicMock())
    win._build_panel.get_selected_product_name.return_value = "industrial_plc"
    win._build_panel.get_build_config.return_value = {"arch": "arm", "ram_mb": 8}
    return win


def ticks_in_one_second(win):
    before = win._app.tick_count
    win.timer.advance(1000)
    return win._app.tick_count - before


def test_runs_ten_ticks_a_second(window):
    window._on_build()
    ticks = ticks_in_one_second(window)
    assert ticks == 10


@pytest.mark.parametrize("presses", [1, 2, 3, 10])
def test_pause_and_resume_keep_the_speed(window, presses):
    window._on_build()
    for _ in range(presses):
        window._on_pause()
        window.timer.advance(250)
        window._on_pause()
        window.timer.advance(250)
    ticks = ticks_in_one_second(window)
    assert ticks == 10


def test_paused_window_does_not_tick(window):
    window._on_build()
    window._on_pause()
    ticks = ticks_in_one_second(window)
    assert ticks == 0


@pytest.mark.parametrize("press", ["_on_stop", "_on_reset"])
def test_quick_rebuild_keeps_the_speed(window, press):
    window._on_build()
    window.timer.advance(150)
    getattr(window, press)()
    window._on_build()  # before the last 100 ms timer has run out
    ticks = ticks_in_one_second(window)
    assert ticks == 10


def test_stop_ends_the_loop(window):
    window._on_build()
    window._on_stop()
    ticks = ticks_in_one_second(window)
    assert ticks == 0
    assert not window.timer.jobs
