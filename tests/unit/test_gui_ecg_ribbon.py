# SPDX-License-Identifier: MIT
"""The 3D patient monitor draws each ECG sample once."""
from unittest.mock import MagicMock

from eosim.gui.renderers.medical import MedicalRenderer


def ribbon_after(ticks, window=64):
    """Feed a rolling window that gains one numbered sample per tick."""
    renderer = MedicalRenderer()
    for tick in range(ticks):
        samples = [float(n) for n in range(tick, tick + window)]
        renderer.update(MagicMock(), {"ecg_waveform": samples})
    return renderer._ecg_buf


def test_first_frame_shows_the_whole_window():
    assert ribbon_after(1) == [float(n) for n in range(64)]


def test_later_frames_add_one_sample_each():
    assert ribbon_after(50) == [float(n) for n in range(64 + 49)]


def test_ribbon_keeps_the_newest_200_samples():
    ribbon = ribbon_after(300)
    assert ribbon == [float(n) for n in range(163, 363)]
