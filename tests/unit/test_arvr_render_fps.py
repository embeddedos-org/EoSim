# SPDX-License-Identifier: MIT
"""Regression test: high_fidelity_render must report its own frame rate and latency."""

import random

import pytest

from eosim.engine.native.simulators.ar_vr import ARVRSimulator


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


def _run(scenario, seed, ticks=50, sim=None):
    if sim is None:
        random.seed(seed)
        sim = ARVRSimulator(FakeVM())
        sim.setup()
    if scenario:
        sim.load_scenario(scenario)
    fps, latency = [], []
    for _ in range(ticks):
        sim.tick()
        # Read through the public interface (TESTING.md: "Test behaviour through the
        # public interface, not private internals"), so the assertions below pin what
        # a caller actually receives, not what the simulator happens to store.
        state = sim.get_state()
        fps.append(state["fps"])
        latency.append(state["latency_ms"])
    return sim, fps, latency


def _mean(values):
    return sum(values) / len(values)


@pytest.mark.parametrize("seed", range(200))
def test_high_fidelity_render_reports_its_frame_rate_and_latency(seed):
    _, fps, latency = _run("high_fidelity_render", seed)
    # The scenario draws about 72 fps (sigma 5) and 15 ms (sigma 2) each tick, against
    # the headset's normal 90 fps and 11 ms. Over 50 ticks the means' sigmas are about
    # 0.7 fps and 0.3 ms, so these bounds are more than 5 sigma wide.
    assert 68 < _mean(fps) < 76, fps
    assert 13.5 < _mean(latency) < 16.5, latency
    # The scenario's own floors.
    assert min(fps) >= 30
    assert min(latency) >= 8


@pytest.mark.parametrize(
    "scenario", ["", "tracking_calibration", "hand_tracking", "room_scan", "passthrough"]
)
@pytest.mark.parametrize("seed", range(20))
def test_other_scenarios_keep_the_normal_frame_rate(scenario, seed):
    _, fps, latency = _run(scenario, seed)
    # 90 fps (sigma 2) and 11 ms (sigma 1): bounds of more than 5 sigma on 50 ticks.
    assert 88 < _mean(fps) < 92, fps
    assert 10.25 < _mean(latency) < 11.75, latency


@pytest.mark.parametrize("seed", range(20))
def test_frame_rate_recovers_after_the_benchmark(seed):
    sim, fps, _ = _run("high_fidelity_render", seed, ticks=20)
    assert _mean(fps) < 80
    _, fps, latency = _run("passthrough", seed, ticks=20, sim=sim)
    assert 87 < _mean(fps) < 93, fps
    assert 9.75 < _mean(latency) < 12.25, latency
