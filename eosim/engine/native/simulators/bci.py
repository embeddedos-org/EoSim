# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""BCI harness — synthetic 8-channel EEG stream for the eBCI-Lite headband.

Implements ``docs/bci-harness-spec.md`` (BIO1): a synthetic ADS1299-shaped
8-channel stream, ``eai_bci_sample_t``-compatible (8 float channels in uV,
``timestamp_us``, per-sample ``quality``), at 256 Hz, feeding a 256-sample
ring, with scriptable per-channel electrode faults, stale-data injection,
and a fail-closed safe state.

Honesty notes (carried from the spec — do not weaken them):

- The stream is SYNTHETIC. The TI ADS1299 datasheet itself was NOT read;
  numeric levels here come from the harness configuration below, not from
  datasheet electrical behaviour. No datasheet fidelity is claimed.
- The harness is a signal source and fault injector. It does NOT decode:
  no intent class is ever produced here (``get_intent()`` always returns
  ``None``); intent decoding is the eAI ``bci/`` decoder's job (BIO2).
  The decoder confidence floor on synthetic tones is therefore still
  UNVERIFIED — there is no decoder in EoSim to measure it against.
- Impedance is NEVER invented: ``get_impedance()`` always returns NaN
  ("not measured"), following the eNI #63 precedent.
- Raw neural samples are never logged by default (BIO5 governance
  constraint): ``get_state()`` reports counts and flags only.

Pinned by this implementation (recorded in the spec):

- ``quality`` bit layout: bit ``ch`` set means channel ``ch`` is invalid;
  a clean sample carries ``QUALITY_CLEAN`` (0x00). ``types.h`` declares the
  field but assigns no bit meanings; this layout is the harness's fix.
- Alpha band: 8-13 Hz, configured here as the harness's test-tone band.
  No first-party source pins the alpha limits; the eAI threshold decoder
  takes its band limits as caller configuration, so 8-13 Hz is a harness
  configuration choice, not a decoder- or datasheet-derived value.
- Recovery: after a fault or stale episode clears, the stream must show
  ``RECOVERY_CLEAN_FRAMES`` consecutive clean frames before intent may
  resume — never on a single clean frame.
"""

import math
import random

NUM_CHANNELS = 8
DEFAULT_SAMPLE_RATE_HZ = 256
RING_SIZE = 256
QUALITY_CLEAN = 0x00
ALPHA_BAND_HZ = (8.0, 13.0)
ALPHA_TONE_HZ = 10.0
ALPHA_TONE_AMPLITUDE_UV = 20.0
RECOVERY_CLEAN_FRAMES = 16
DROPOUT_FROZEN_SAMPLES = 8
DROPOUT_LIVE_SAMPLES = 8
FAULT_MODES = ("open", "dropout", "high_z")
STALE_MODES = ("frozen", "gap")


def _quality_bit(channel: int) -> int:
    return 1 << channel


class BciSimulator:
    """Synthetic BCI harness for the eBCI-Lite headband (BIO1).

    One :meth:`tick` emits exactly one ``eai_bci_sample_t``-shaped frame
    into a 256-sample ring. Follows the simulator house pattern
    (``setup`` / ``tick`` / ``get_state`` / ``load_scenario``).
    """

    PRODUCT_TYPE = "bci"
    DISPLAY_NAME = "BCI Harness (eBCI-Lite)"

    SCENARIOS = {
        "resting": {"description": "Band-limited noise only, no test tone"},
        "alpha_burst": {
            "description": "10 Hz alpha-band tone bursts on channel 0 (1 s on / 1 s off)"
        },
    }

    def __init__(self, vm, seed: int = 20261208):
        self.vm = vm
        self.tick_count = 0
        self.state = {}
        self.scenario = ""
        self._scenario_step = 0
        self.sample_rate_hz = DEFAULT_SAMPLE_RATE_HZ
        self._rng = random.Random(seed)
        self._noise = self._build_noise_model()
        self._tone_enabled = False
        self._tone_channel = 0
        self._tone_freq_hz = ALPHA_TONE_HZ
        self._tone_amplitude_uv = ALPHA_TONE_AMPLITUDE_UV
        self._sample_index = 0
        self._ring: list = []
        self._faults: dict = {}
        self._stale_injection = None
        self._stale = False
        self._gap_pending = False
        self._frames_missing = 0
        self._clean_frames = 0
        self._last_timestamp_us = None
        self._last_good = [0.0] * NUM_CHANNELS

    def _build_noise_model(self):
        """Per-channel band-limited noise: three sinusoids each, seeded."""
        model = []
        for _ in range(NUM_CHANNELS):
            components = []
            for _ in range(3):
                components.append(
                    (
                        self._rng.uniform(0.5, 30.0),
                        self._rng.uniform(0.0, 2.0 * math.pi),
                        self._rng.uniform(1.0, 4.0),
                    )
                )
            model.append(components)
        return model

    def setup(self):
        # No ADS1299 peripheral class exists in EoSim yet; the harness is
        # the signal source, not a register-level peripheral model.
        self.state = {
            "streaming": False,
            "sample_count": 0,
            "faults_active": [],
            "stale": False,
            "intent_valid": False,
            "clean_frames": 0,
            "frames_missing": 0,
            "scenario": "",
        }

    def load_scenario(self, name: str):
        if name not in self.SCENARIOS:
            return
        self.scenario = name
        self._scenario_step = 0
        self.state["scenario"] = name
        self._tone_enabled = name == "alpha_burst"

    def start(self):
        """Begin streaming; intent stays gated until the recovery bar is met."""
        self.state["streaming"] = True

    def stop(self):
        self.state["streaming"] = False

    # -- signal generation -------------------------------------------------

    def _live_value(self, channel: int, t_s: float) -> float:
        value = 0.0
        for freq_hz, phase, amplitude_uv in self._noise[channel]:
            value += amplitude_uv * math.sin(2.0 * math.pi * freq_hz * t_s + phase)
        if self._tone_enabled and channel == self._tone_channel:
            # Alpha burst: 1 s on / 1 s off, keyed on whole seconds.
            if int(t_s) % 2 == 0:
                value += self._tone_amplitude_uv * math.sin(
                    2.0 * math.pi * self._tone_freq_hz * t_s
                )
        return value

    def _timestamp_us(self, index: int) -> int:
        return index * 1_000_000 // self.sample_rate_hz

    # -- fault injection (spec section 3) -----------------------------------

    def inject_fault(self, channel: int, mode: str, duration_samples: int):
        """Script a per-channel electrode fault for ``duration_samples`` ticks.

        Modes: ``open`` (flatline at the onset value), ``dropout``
        (8 frozen / 8 live samples, repeating), ``high_z`` (value held at
        the last good value). Raises ``ValueError`` on a bad channel, mode,
        or duration.
        """
        if not 0 <= channel < NUM_CHANNELS:
            raise ValueError(f"channel out of range: {channel}")
        if mode not in FAULT_MODES:
            raise ValueError(f"unknown fault mode: {mode}")
        if duration_samples <= 0:
            raise ValueError(f"duration must be positive: {duration_samples}")
        self._faults[channel] = {
            "mode": mode,
            "remaining": duration_samples,
            "elapsed": 0,
            "onset_value": self._last_good[channel],
        }

    def clear_fault(self, channel: int):
        self._faults.pop(channel, None)

    def clear_all_faults(self):
        self._faults.clear()

    def get_impedance(self, channel: int) -> float:
        """Electrode impedance in ohms. Always NaN: never measured, never invented."""
        if not 0 <= channel < NUM_CHANNELS:
            raise ValueError(f"channel out of range: {channel}")
        return math.nan

    # -- stale-data injection (spec section 4) ------------------------------

    def inject_stale(self, mode: str, duration_samples: int):
        """Script stale data: ``frozen`` repeats ``timestamp_us``; ``gap`` drops frames."""
        if mode not in STALE_MODES:
            raise ValueError(f"unknown stale mode: {mode}")
        if duration_samples <= 0:
            raise ValueError(f"duration must be positive: {duration_samples}")
        self._stale_injection = {"mode": mode, "remaining": duration_samples}

    # -- fail-closed safe state (spec section 4) ----------------------------

    @property
    def is_stale(self) -> bool:
        return self._stale

    @property
    def faults_active(self) -> list:
        return sorted(self._faults)

    @property
    def intent_valid(self) -> bool:
        """Whether a decoder may trust this stream for intent.

        False while any fault is active, while stale is latched, and until
        ``RECOVERY_CLEAN_FRAMES`` consecutive clean frames have been seen
        after the last fault/stale clearance. Never True on one clean frame.
        """
        return not self._faults and not self._stale and self._clean_frames >= RECOVERY_CLEAN_FRAMES

    def get_intent(self):
        """No intent class is ever produced by the harness (no decoder here).

        Returns ``None`` always; the eAI ``bci/`` decoder (BIO2) is the
        system under test. The fail-closed contract lives in
        :attr:`intent_valid`: callers must not report intent from a stream
        for which it is False.
        """
        return None

    def get_signal(self) -> dict:
        """Ring snapshot mirroring ``eai_bci_signal_t``."""
        return {
            "samples": list(self._ring),
            "head": len(self._ring) % RING_SIZE,
            "count": len(self._ring),
            "num_channels": NUM_CHANNELS,
            "sample_rate_hz": self.sample_rate_hz,
        }

    # -- tick -----------------------------------------------------------------

    def _fault_value(self, channel: int, live: float) -> float:
        fault = self._faults[channel]
        mode = fault["mode"]
        if mode == "open":
            return fault["onset_value"]
        if mode == "high_z":
            return self._last_good[channel]
        # dropout: frozen bursts, then live again, repeating.
        cycle = fault["elapsed"] % (DROPOUT_FROZEN_SAMPLES + DROPOUT_LIVE_SAMPLES)
        if cycle < DROPOUT_FROZEN_SAMPLES:
            return self._last_good[channel]
        return live

    def tick(self):
        self.tick_count += 1
        for name, dev in self.vm.peripherals.items():
            if hasattr(dev, "simulate_tick"):
                dev.simulate_tick()

        stale_mode = None
        if self._stale_injection is not None:
            stale_mode = self._stale_injection["mode"]
            self._stale_injection["remaining"] -= 1
            if self._stale_injection["remaining"] <= 0:
                self._stale_injection = None

        if stale_mode == "gap":
            # Frames go missing: no frame is pushed, the ring count stalls.
            self._frames_missing += 1
            self._gap_pending = True
            self._clean_frames = 0
            self._sync_state()
            return

        index = self._sample_index
        self._sample_index += 1
        t_s = index / self.sample_rate_hz
        timestamp_us = self._timestamp_us(index)
        if stale_mode == "frozen" and self._last_timestamp_us is not None:
            timestamp_us = self._last_timestamp_us

        # A fault active on this tick faults this frame even when its last
        # sample expires mid-tick (the fault entry is deleted from
        # self._faults below); the frame must not count toward the
        # clean-frame recovery bar.
        fault_active_this_tick = bool(self._faults)

        channels = []
        quality = QUALITY_CLEAN
        for ch in range(NUM_CHANNELS):
            live = self._live_value(ch, t_s)
            if ch in self._faults:
                fault = self._faults[ch]
                value = self._fault_value(ch, live)
                quality |= _quality_bit(ch)
                fault["remaining"] -= 1
                fault["elapsed"] += 1
                if fault["remaining"] <= 0:
                    del self._faults[ch]
            else:
                value = live
                self._last_good[ch] = live
            channels.append(value)

        frame = {"channels": channels, "timestamp_us": timestamp_us, "quality": quality}
        self._ring.append(frame)
        if len(self._ring) > RING_SIZE:
            self._ring.pop(0)

        # Stale detection: a timestamp that does not advance, or a frame
        # index that jumps over a gap, flags the stream stale.
        timestamp_advanced = (
            self._last_timestamp_us is None or timestamp_us > self._last_timestamp_us
        )
        if not timestamp_advanced:
            self._stale = True
        if self._gap_pending:
            self._stale = True
            self._gap_pending = False
        self._last_timestamp_us = timestamp_us

        # A frame is clean when it carries no fault, no stale injection ran
        # on this tick, and its timestamp advanced. The latched stale flag
        # does NOT block the count: recovery is measured in clean frames
        # after the episode, and the latch clears once the bar is met.
        clean = not fault_active_this_tick and stale_mode is None and timestamp_advanced
        if clean:
            self._clean_frames += 1
            if self._clean_frames >= RECOVERY_CLEAN_FRAMES:
                self._stale = False
        else:
            self._clean_frames = 0
        self._sync_state()

    def _sync_state(self):
        self.state.update(
            {
                "sample_count": len(self._ring),
                "faults_active": self.faults_active,
                "stale": self._stale,
                "intent_valid": self.intent_valid,
                "clean_frames": self._clean_frames,
                "frames_missing": self._frames_missing,
            }
        )

    def get_state(self) -> dict:
        # Summary only — raw neural samples are never logged or exposed here.
        return dict(self.state)

    def get_status_text(self) -> str:
        return (
            f"{self.DISPLAY_NAME} | Tick {self.tick_count} | "
            f"samples {len(self._ring)} | stale={self._stale} "
            f"| intent_valid={self.intent_valid}"
        )

    def reset(self):
        self.tick_count = 0
        self._ring = []
        self._faults = {}
        self._stale_injection = None
        self._stale = False
        self._gap_pending = False
        self._frames_missing = 0
        self._clean_frames = 0
        self._last_timestamp_us = None
        self._sample_index = 0
        self._last_good = [0.0] * NUM_CHANNELS
        # setup() writes "scenario": "" into the state but leaves the loaded
        # scenario running; clear it as every other simulator's reset() does.
        self.scenario = ""
        self._scenario_step = 0
        self.setup()


# The spec calls this component the BCI harness; the simulator class above
# is the same object under the house naming pattern.
BciHarness = BciSimulator
