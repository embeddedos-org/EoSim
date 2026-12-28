# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""CameraModule counts frames at the rate its fps register reports (#284)."""

import pytest

from eosim.engine.native.peripherals.sensors_imaging import CameraModule

TICKS_PER_SECOND = 100


@pytest.mark.parametrize("fps", [1, 24, 25, 30, 50, 60, 100, 120])
def test_frames_per_second_match_the_fps_register(fps):
    cam = CameraModule()
    cam.fps = fps
    for second in range(1, 4):
        for _ in range(TICKS_PER_SECOND):
            cam.simulate_tick()
        assert cam.read_reg(0x00) == fps * second
    assert cam.read_reg(0x04) == fps


def test_changing_fps_keeps_the_frames_already_counted():
    cam = CameraModule()
    for _ in range(TICKS_PER_SECOND):
        cam.simulate_tick()
    cam.fps = 60
    for _ in range(TICKS_PER_SECOND):
        cam.simulate_tick()
    assert cam.frame_count == 90


def test_zero_fps_counts_nothing():
    cam = CameraModule()
    cam.fps = 0
    cam.simulate_tick()
    assert cam.frame_count == 0
