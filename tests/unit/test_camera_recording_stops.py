# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Home camera recording stops when the motion clip or the recording scenario ends (#237)."""

import random

import pytest

from eosim.engine.native.simulators.camera import HomeCameraSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


@pytest.fixture
def sim():
    random.seed(1)
    s = HomeCameraSimulator(FakeVM())
    s.setup()
    return s


def run(sim, scenario, ticks):
    sim.load_scenario(scenario)
    for _ in range(ticks):
        sim.tick()


def test_motion_detect_stops_recording_when_the_clip_ends(sim):
    sim.load_scenario("motion_detect")
    started = stopped = 0
    was_recording = False
    for _ in range(1000):
        sim.tick()
        if sim.state["recording"] and not was_recording:
            started += 1
        if was_recording and not sim.state["recording"]:
            stopped += 1
            assert sim.state["motion_detected"] is False
        was_recording = sim.state["recording"]
    assert started > 1
    assert stopped >= started - 1


def test_loading_another_scenario_stops_the_live_stream(sim):
    run(sim, "live_stream", 50)
    assert sim.state["recording"] is True
    assert sim.state["stream_fps"] == 30
    run(sim, "pan_tilt", 10)
    assert sim.state["recording"] is False
    assert sim.state["stream_fps"] == 0


def test_cloud_upload_after_live_stream_drains_storage(sim):
    run(sim, "live_stream", 200)
    start = sim.state["storage_used_mb"]
    assert start > 90
    run(sim, "cloud_upload", 200)
    # cloud_upload removes 10 MB per 20 ticks while more than 10 MB is stored.
    assert sim.state["storage_used_mb"] <= 10


def test_live_stream_records_for_as_long_as_it_runs(sim):
    """Guard: the live stream itself keeps recording at 30 fps every tick."""
    sim.load_scenario("live_stream")
    for _ in range(100):
        sim.tick()
        assert sim.state["recording"] is True
        assert sim.state["stream_fps"] == 30
