# BCI Harness Specification — EoSim (BIO1)

> **Status: specification + implementation.** The harness is implemented in
> `eosim/engine/native/simulators/bci.py`, registered as platform
> `eosim/platforms/bci/` and covered by `tests/simulation/test_bci_harness.py`
> (BIO1 implementation slice, loop/2026-12-08-bio1-bci-harness). The
> implementation records the pinned values this spec owed (§1, §2, §5) below;
> the items still open are listed under Unverified items.
>
> The harness is **simulated**. It certifies nothing, and it simulates **no certified
> medical device**. The eBCI-Lite headband it models is a concept-stage design
> (see Sources).

## Overview

A developer building a brain–computer-interface (BCI) device against EmbeddedOS
currently cannot start in simulation: EoSim has no BCI simulation at all — a code
search for `bci` in EoSim returns one hit, in `README.md` only. The eBCI-Lite
headband (8-channel dry-electrode EEG, nRF5340, ADS1299 front-end) therefore has
no simulated sensor to develop against, so its defining sensor is missing from
the first step of the journey.

BIO1 specifies the harness that closes that gap: a synthetic 8-channel EEG
stream, shaped like the ADS1299 front-end's output, feeding the eAI `bci/`
intent decoder — with scriptable electrode faults and stale-data injection, and
a fail-closed safe state.

- **Seam + journey stage:** starting — a BCI developer gets a specified sim
  harness path instead of no sensor at all.
- **Domain:** bioelectronics (domain register BIO1, selected → specified on merge).
- **Contract change:** no. **Architecture impact:** no. The harness is a new
  EoSim simulation surface; it changes no cross-repo contract.
- **Home repo:** EoSim (`master`).

## Sources read

Every factual claim below traces to one of these first-party sources, all read
live on 2026-12-07 unless marked otherwise. Claims that could not be verified
from a first-party read are labelled **UNVERIFIED** in place, not asserted.

| Source | What was read | What it fixes |
|--------|---------------|---------------|
| eAI `bci/include/eai_bci/types.h` (master) | `EAI_BCI_MAX_CHANNELS 8`; `eai_bci_sample_t { float channels[8]; uint64_t timestamp_us; uint8_t quality; }`; `eai_bci_signal_t` 256-sample ring (`head`, `count`, `num_channels`, `sample_rate_hz`); `eai_bci_intent_t { label[64]; confidence; class_id; timestamp_us; }`; `EAI_BCI_MAX_CLASSES 8` | Stream and intent shapes (§1, §5) |
| eAI `bci/include/eai_bci/api.h` (master) | `eai_bci_create/start/stop/poll`, `eai_bci_get_intent`, `eai_bci_get_signal`, `eai_bci_get_channel_count`, `eai_bci_get_sample_rate` | Decoder driving surface (§1) |
| eAI `bci/include/eai_bci/decoder.h` (master) | Decoder types `EAI_BCI_DEC_THRESHOLD`, `EAI_BCI_DEC_FFT_BAND`, `EAI_BCI_DEC_SNN`, `EAI_BCI_DEC_TINYML`, `EAI_BCI_DEC_CUSTOM`; ops table (`init` / `decode` / `reset` / `shutdown`); `eai_bci_decoder_threshold_ops`, `eai_bci_decoder_snn_ops` | Decoder order (§1) |
| ePhysicalAI-PCB-Hardware-Designs `future_designs/eBCI-Lite/product_datasheet.md`, blob `5dcf5edb` (2,325 B) | nRF5340 BLE 5.3 MCU; ADS1299 8-channel 24-bit EEG front-end; 8× dry gold spring electrodes; BNO086 IMU; 600 mAh LiPo; concept status — "electrode placement + intent decoder TBD", "certifies nothing" | Headband the harness models |
| eNI #63 (merged 2026-11-19, closed) | `eni_eeg_connect()` accepts only `sim:<name>`, fails closed otherwise; impedance is NaN ("not measured"), never invented; filter is a real per-channel RBJ biquad chain (2nd-order HP/LP + notch Q=30); tone response measured at fs 256 Hz (low 0.5 / high 100 / notch 60 Hz); tests 13/13 EEG + 56/56 suite | Honesty precedent (§3, §4); the 256 Hz default (§1) |
| EoSim master head `2186da02` (EoSim #148 merged) | `eosim/platforms/` holds `physiology-sim` (nearest sim) and `nrf5340` (headband MCU); `tests/simulation/` holds 1 file today (`test_emulation_simulation.py`) | Placement (§6) |

## 1. Stream shape

The harness emits frames compatible with `eai_bci_sample_t` as defined in
eAI `bci/include/eai_bci/types.h`:

| Field | Value / rule |
|-------|--------------|
| `channels[8]` | `float`, µV, one value per EEG channel. Channel count is `EAI_BCI_MAX_CHANNELS` (8); fewer channels are not a supported configuration. |
| `timestamp_us` | `uint64_t`, strictly monotonic while streaming (see §4 for the frozen-timestamp fault). |
| `quality` | `uint8_t`, per-sample quality flags. A faulted channel is marked invalid here (see §3); a sample whose channels are all valid carries the clean quality value. Bit layout, fixed by the implementation slice: bit `ch` set means channel `ch` is invalid; a sample whose channels are all valid carries `0x00`. (`types.h` declares the field but assigns no bit meanings; this layout is the harness's fix, recorded here.) |
| Sample rate | Default **256 Hz** — the fs eNI #63 measured its tone response at (low 0.5 / high 100 / notch 60 Hz). Configurable; the configured rate is reported through the `sample_rate_hz` field of `eai_bci_signal_t`. |
| Ring | Frames accumulate in an `eai_bci_signal_t` 256-sample ring (`EAI_BCI_RING_SIZE` 256), as defined in `types.h`. |

The stream feeds the eAI `bci/` decoder through the `eai_bci_*` API
(`create` / `start` / `poll` / `get_intent` / `get_signal`). Decoder order:
**threshold first, SNN second** (the two decoder ops declared in
`decoder.h` and present in `bci/`). The harness **does not re-implement
decoding** — it is a signal source and fault injector, and the decoder is
the system under test.

**Signal model.** Per-channel band-limited noise plus selectable test tones /
alpha-band bursts, so a decoder can be driven to a known intent class. The
test-signal parameters (tone frequencies, burst durations, noise level) are
configuration, fixed in the implementation slice; no numeric signal levels are
pinned by this spec. The alpha band is pinned by the implementation slice as **8–13 Hz** (test tone
10 Hz), recorded here. Provenance: a harness configuration choice, not a
decoder- or datasheet-derived value — the eAI threshold decoder takes its
band limits as caller configuration (`eai_bci_preprocess_init` low/high Hz)
and pins none itself, and the TI datasheet was not read (see Unverified
items, item 1).

## 2. Placement

- **Home (confirmed at implementation):** `eosim/platforms/bci/`
  (`platform.yml` + `tests.yml`) registers the platform; the harness code
  lives in `eosim/engine/native/simulators/bci.py` (`BciSimulator`,
  `SimulatorFactory` key `"bci"`), following the simulator house pattern —
  `eosim/platforms/` holds YAML-only platform data, no Python, so the code
  could not live there. Nearest existing sim is
  `eosim/platforms/physiology-sim/` (`platform.yml`: `name: physiology-sim`,
  `domain: physiology`, `modeling: continuous`); the headband MCU,
  `eosim/platforms/nrf5340/`, is already present. Domain recorded as
  `physiology`: the platform schema (`eosim/core/schema.py`) has no
  `bioelectronics` domain, and physiology is the nearest valid one.
- **Tests:** new `tests/simulation/test_bci_harness.py` (§5).
  `tests/simulation/` holds 1 file today (`test_emulation_simulation.py`).

## 3. Electrode-fault injection

Faults are per-channel and scriptable (a test or scenario selects channel,
fault mode, and duration). Faulted channels are marked invalid in the
sample's `quality` field; intent derived from a faulted channel is invalid
(§4).

| Fault mode | Stream behaviour | Impedance |
|------------|------------------|-----------|
| Open electrode | Channel flatlines (constant value, no signal) | NaN — "not measured" |
| Intermittent contact (dropout) | Dropout bursts: the channel value freezes or drops out for scripted intervals, then resumes | NaN while faulted |
| High impedance | `quality` flag set, value held at its last good value | NaN — "not measured" |

**Impedance is never invented.** This mirrors the eNI #63 precedent: the
old eNI EEG provider returned fabricated impedance values
(`5.0 + (ch % 10) * 0.5`) with nothing attached; #63 replaced that with NaN
and a failing `eni_eeg_check_impedance()`. The BCI harness carries the same
rule — a channel whose impedance was not measured reports NaN, and any
signal-quality gate built on the harness must treat NaN as "unknown", never
as a passing value.

## 4. Stale-data injection and the fail-closed safe state

**Stale-data injection.** Two scripted modes:

- **Frozen `timestamp_us`:** frames repeat with no time advance. The harness
  detects it (timestamp not advancing) and flags the stream stale.
- **Gap injection:** frames go missing. The harness detects it (ring-count
  stall) and flags the stream stale.

**Safe state (domain register rule).** On electrode fault, stale data, or
classifier-signature failure: **flag intent invalid and stop reporting.
Never synthesise intent.** Concretely:

- `eai_bci_get_intent()` must not return a confident class for a stream that
  is faulted or stale; the intent is invalid.
- No intent is reported from a channel marked invalid in `quality`.
- When the fault clears, the stream may recover and intent may resume — but
  only after the stream is demonstrably good again (§5d), never on the
  strength of a single clean frame.

## 5. Decoder test shape

New `tests/simulation/test_bci_harness.py`, with four test shapes. Fail-closed
assertions throughout: **a test that cannot distinguish "no signal" from
"signal" fails.**

- **(a) Known signal → expected intent.** A known synthetic signal drives the
  decoder to an expected intent class, with a confidence floor. The numeric
  confidence floor is **still UNVERIFIED**: no decoder runs in EoSim (the
  harness emits no intent class — see §5, implementation note), so there is
  nothing to measure it against yet. The implementation slice tests what it
  can — the known 10 Hz alpha tone is present in the stream at the expected
  frequency — and the floor is owed when BIO2 attaches the eAI decoder.
- **(b) Each fault mode → intent invalid.** For open, dropout, and
  high-impedance faults: no confident class is emitted while the fault holds.
- **(c) Stale / frozen stream → flagged stale, intent invalid.** Frozen
  `timestamp_us` and gap injection are both detected and flagged, and no
  intent is reported.
- **(d) Fault cleared → stream recovers, intent resumes.** After the fault
  clears and the stream is good again, intent reporting resumes.

## 6. Governance and scope

- **Neural-data governance.** The harness must not log raw neural samples by
  default. Governance text lands with the BIO2 intent-decoder contract, not
  with the harness (BIO5 is gated on BIO1/BIO2); this bullet records the
  constraint so the implementation slice does not build a logging default
  that BIO5 then has to remove.
- **Out of scope for the harness:** real-adapter support (a real headset
  adapter remains separate work, as in eNI #63); the BIO2 intent-decoder
  contract; the BIO4 AAC keyboard; any medical claim. The harness simulates
  a concept-stage headband; it is not a medical device, does not simulate a
  certified medical device, and certifies nothing.
- **Dependencies:** none beyond what is already in-tree or merged — eAI
  `bci/` and eNI #63. BIO2 (intent-decoder contract) is gated on BIO1: the
  harness is its test surface.
- **CI:** the EoSim suite on the implementation PR must stay green; no new
  external dependency.

## Unverified items (owed at implementation time)

1. **TI ADS1299 datasheet itself was not read.** The source read for this
   spec is the eBCI-Lite *concept* datasheet in ePhysicalAI-PCB-Hardware-Designs, which
   names the ADS1299 8-channel 24-bit front-end but is not TI's datasheet.
   ADS1299 electrical behaviour — input range, noise floor, CMRR, exact
   24-bit scaling — is **UNVERIFIED** and must be read from TI's datasheet
   before the stream generator pins numeric levels.
2. **`quality` bit layout** — PINNED by the implementation slice (§1):
   bit `ch` set means channel `ch` is invalid; clean sample carries `0x00`.
3. **Alpha-band numeric limits** — PINNED by the implementation slice (§1):
   8–13 Hz, test tone 10 Hz, as a harness configuration choice (see §1 for
   provenance; not datasheet- or decoder-derived).
4. **Decoder confidence floor on synthetic tones** (§5a) — STILL OPEN: no
   decoder runs in EoSim yet; owed when BIO2 attaches the eAI decoder.

---

*BIO1 — EoSim BCI harness specification + implementation record.
Implementation: loop/2026-12-08-bio1-bci-harness. Refs #157.*
