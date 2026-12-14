# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""BCI harness tests — spec section 5 (BIO1).

Covers stream shape/rate, each fault mode, stale-data detection, and the
fail-closed transition. Fail-closed assertions throughout: a test that
cannot distinguish "no signal" from "signal" fails.

Honesty: the harness emits no intent class (no decoder runs in EoSim), so
these tests assert the fail-closed GATE (``intent_valid`` / ``get_intent()``
returning ``None``) and the presence of the known test tone in the stream —
not a decoder intent class or a confidence floor, which remain UNVERIFIED
until the BIO2 decoder contract lands.
"""

import math

import pytest

from eosim.engine.native.simulators import SimulatorFactory
from eosim.engine.native.simulators.bci import (
    ALPHA_TONE_HZ,
    NUM_CHANNELS,
    QUALITY_CLEAN,
    RECOVERY_CLEAN_FRAMES,
    RING_SIZE,
    BciSimulator,
)


class FakeVM:
    def __init__(self):
        self.peripherals = {}

    def add_peripheral(self, name, dev):
        self.peripherals[name] = dev


@pytest.fixture
def harness():
    sim = BciSimulator(FakeVM())
    sim.setup()
    sim.start()
    return sim


def _tick(sim, n):
    for _ in range(n):
        sim.tick()


def _goertzel(samples, freq_hz, sample_rate_hz):
    """Single-bin DFT power at ``freq_hz`` (no numpy in EoSim's deps)."""
    n = len(samples)
    k = int(round(freq_hz * n / sample_rate_hz))
    omega = 2.0 * math.pi * k / n
    coeff = 2.0 * math.cos(omega)
    s_prev, s_prev2 = 0.0, 0.0
    for x in samples:
        s = x + coeff * s_prev - s_prev2
        s_prev2, s_prev = s_prev, s
    power = s_prev2 * s_prev2 + s_prev * s_prev - coeff * s_prev * s_prev2
    return power


def test_stream_shape_eight_channels(harness):
    _tick(harness, 5)
    signal = harness.get_signal()
    assert signal["num_channels"] == NUM_CHANNELS == 8
    assert signal["sample_rate_hz"] == 256
    assert signal["count"] == 5
    sample = signal["samples"][-1]
    assert len(sample["channels"]) == 8
    assert all(isinstance(v, float) for v in sample["channels"])
    assert sample["quality"] == QUALITY_CLEAN
    assert isinstance(sample["timestamp_us"], int)


def test_timestamps_strictly_monotonic_while_streaming(harness):
    _tick(harness, 64)
    stamps = [s["timestamp_us"] for s in harness.get_signal()["samples"]]
    assert all(b > a for a, b in zip(stamps, stamps[1:]))


def test_sample_rate_256_hz(harness):
    _tick(harness, 200)  # under the 256-sample ring, so no frames drop
    stamps = [s["timestamp_us"] for s in harness.get_signal()["samples"]]
    intervals = {b - a for a, b in zip(stamps, stamps[1:])}
    # 1e6 / 256 us per frame; integer timestamps alternate 3906 / 3907.
    assert intervals <= {3906, 3907}
    assert stamps[-1] - stamps[0] == 199 * 1_000_000 // 256


def test_ring_holds_256_samples(harness):
    _tick(harness, RING_SIZE + 44)
    signal = harness.get_signal()
    assert signal["count"] == RING_SIZE
    stamps = [s["timestamp_us"] for s in signal["samples"]]
    assert all(b > a for a, b in zip(stamps, stamps[1:]))
    assert stamps[0] > 0  # oldest frames dropped, not duplicated


def test_known_alpha_tone_present_in_stream(harness):
    harness.load_scenario("alpha_burst")
    _tick(harness, 256)  # first second: tone on (1 s on / 1 s off)
    ch0 = [s["channels"][0] for s in harness.get_signal()["samples"]]
    tone = _goertzel(ch0, ALPHA_TONE_HZ, 256)
    assert tone > _goertzel(ch0, 6.0, 256)
    assert tone > _goertzel(ch0, 20.0, 256)
    assert tone > 0


def test_open_electrode_flatlines_and_invalidates(harness):
    _tick(harness, 20)
    harness.inject_fault(2, "open", 10)
    _tick(harness, 10)
    frames = harness.get_signal()["samples"][-10:]
    values = [f["channels"][2] for f in frames]
    assert len(set(values)) == 1  # flatline: constant value, no signal
    assert all(f["quality"] & (1 << 2) for f in frames)
    assert all(not (f["quality"] & ~(1 << 2)) for f in frames)
    assert math.isnan(harness.get_impedance(2))
    assert harness.intent_valid is False
    assert harness.get_intent() is None


def test_dropout_freezes_in_bursts_then_resumes(harness):
    _tick(harness, 20)
    harness.inject_fault(3, "dropout", 32)
    _tick(harness, 32)
    frames = harness.get_signal()["samples"][-32:]
    values = [f["channels"][3] for f in frames]
    assert all(f["quality"] & (1 << 3) for f in frames)
    # Frozen bursts: at least one run of 4+ identical values; live bursts:
    # the channel still varies across the fault window.
    runs, run = 0, 1
    for a, b in zip(values, values[1:]):
        run = run + 1 if a == b else 1
        runs = max(runs, run)
    assert runs >= 4
    assert len(set(values)) > 1
    assert math.isnan(harness.get_impedance(3))
    assert harness.intent_valid is False
    assert harness.get_intent() is None


def test_high_impedance_holds_last_good_value(harness):
    _tick(harness, 20)
    last_good = harness.get_signal()["samples"][-1]["channels"][1]
    harness.inject_fault(1, "high_z", 10)
    _tick(harness, 10)
    frames = harness.get_signal()["samples"][-10:]
    assert all(f["channels"][1] == last_good for f in frames)
    assert all(f["quality"] & (1 << 1) for f in frames)
    assert math.isnan(harness.get_impedance(1))
    assert harness.intent_valid is False
    assert harness.get_intent() is None


def test_frozen_timestamp_flags_stale_and_invalidates(harness):
    _tick(harness, 20)
    harness.inject_stale("frozen", 10)
    _tick(harness, 10)
    stamps = [s["timestamp_us"] for s in harness.get_signal()["samples"][-10:]]
    assert len(set(stamps)) == 1  # no time advance
    assert harness.is_stale is True
    assert harness.intent_valid is False
    assert harness.get_intent() is None


def test_gap_flags_stale_and_invalidates(harness):
    _tick(harness, 20)
    count_before = harness.get_signal()["count"]
    harness.inject_stale("gap", 5)
    _tick(harness, 5)
    assert harness.get_signal()["count"] == count_before  # ring count stalls
    assert harness.get_state()["frames_missing"] == 5
    _tick(harness, 1)  # next frame exposes the jump
    assert harness.is_stale is True
    assert harness.intent_valid is False
    assert harness.get_intent() is None


def test_fail_closed_single_clean_frame_does_not_reopen(harness):
    _tick(harness, 20)
    assert harness.intent_valid is True
    harness.inject_fault(0, "open", 5)
    _tick(harness, 5)
    assert harness.intent_valid is False
    _tick(harness, 1)  # fault cleared; one clean frame only
    assert harness.intent_valid is False
    assert harness.get_intent() is None


def test_recovery_bar_counts_only_truly_clean_frames(harness):
    # The frame on which a fault expires still carries the fault bit, so
    # it must not count toward the 16-clean-frame bar: 15 clean frames
    # after the fault are not enough.
    _tick(harness, 20)
    harness.inject_fault(0, "open", 5)
    _tick(harness, 5)
    assert harness.intent_valid is False
    _tick(harness, RECOVERY_CLEAN_FRAMES - 1)
    assert harness.intent_valid is False
    _tick(harness, 1)
    assert harness.intent_valid is True


def test_recovery_resumes_after_clean_frames(harness):
    _tick(harness, 20)
    harness.inject_fault(0, "open", 5)
    _tick(harness, 5)
    assert harness.intent_valid is False
    _tick(harness, RECOVERY_CLEAN_FRAMES)
    assert harness.intent_valid is True
    assert harness.is_stale is False
    frames = harness.get_signal()["samples"][-RECOVERY_CLEAN_FRAMES:]
    assert all(f["quality"] == QUALITY_CLEAN for f in frames)
    stamps = [f["timestamp_us"] for f in frames]
    assert all(b > a for a, b in zip(stamps, stamps[1:]))


def test_stale_recovery_needs_clean_frames(harness):
    _tick(harness, 20)
    harness.inject_stale("frozen", 5)
    _tick(harness, 5)
    assert harness.is_stale is True
    _tick(harness, RECOVERY_CLEAN_FRAMES - 1)
    assert harness.is_stale is True
    assert harness.intent_valid is False
    _tick(harness, 1)
    assert harness.is_stale is False
    assert harness.intent_valid is True


def test_impedance_never_invented(harness):
    _tick(harness, 5)
    for ch in range(NUM_CHANNELS):
        assert math.isnan(harness.get_impedance(ch))


def test_harness_emits_no_intent_class(harness):
    # No decoder runs in EoSim: even a clean stream yields no intent.
    # Intent reporting resumes only once a decoder (BIO2) is attached;
    # the harness's job is the gate, not the class.
    _tick(harness, 20)
    assert harness.intent_valid is True
    assert harness.get_intent() is None


def test_factory_maps_bci_product_type():
    sim = SimulatorFactory.create("bci", FakeVM())
    assert isinstance(sim, BciSimulator)
    assert sim.PRODUCT_TYPE == "bci"


def test_invalid_fault_and_stale_rejected(harness):
    with pytest.raises(ValueError):
        harness.inject_fault(8, "open", 5)
    with pytest.raises(ValueError):
        harness.inject_fault(0, "noisy", 5)
    with pytest.raises(ValueError):
        harness.inject_fault(0, "open", 0)
    with pytest.raises(ValueError):
        harness.inject_stale("duplicate", 5)
    with pytest.raises(ValueError):
        harness.get_impedance(-1)


def test_state_reports_summary_not_raw_samples(harness):
    _tick(harness, 20)
    state = harness.get_state()
    assert "channels" not in state
    assert "samples" not in state
    assert state["sample_count"] == 20
    assert state["intent_valid"] is True
