# SPDX-License-Identifier: MIT
"""The heart and lungs of the 3D patient move at the patient's own rates."""
import pytest

from eosim.gui.renderers.physiology import PhysiologyRenderer


class Axes:
    """Matplotlib axes that only remember the points of one frame."""

    def __init__(self):
        self.points = []

    def scatter(self, xs, ys, zs, **style):
        self.points.append(xs[0])

    def text(self, *args, **style):
        pass

    def set_title(self, *args, **style):
        pass


def widths(heart_rate, breaths, frames):
    """Half-widths of the drawn heart and right lung in each frame (0.1 s apart)."""
    renderer = PhysiologyRenderer()
    heart, lung = [], []
    for _ in range(frames):
        ax = Axes()
        renderer.update(ax, {"heart_rate": heart_rate, "respiratory_rate": breaths})
        heart.append(max(ax.points[:20]))
        lung.append(max(ax.points[20:]) - 0.8)
    return heart, lung


def beats(values):
    """Count the upward crossings of the middle value."""
    middle = (max(values) + min(values)) / 2
    return sum(a < middle <= b for a, b in zip(values, values[1:]))


@pytest.mark.parametrize("rate", [60, 90, 120])
def test_heart_beats_at_the_heart_rate(rate):
    heart, _ = widths(rate, 15, frames=600)  # one minute
    assert beats(heart) == pytest.approx(rate, abs=1)


def test_lungs_move_at_the_respiratory_rate():
    _, lung = widths(60, 15, frames=600)
    assert beats(lung) == pytest.approx(15, abs=1)


def test_a_stopped_heart_does_not_move():
    heart, _ = widths(0, 15, frames=50)
    assert len(set(heart)) == 1
