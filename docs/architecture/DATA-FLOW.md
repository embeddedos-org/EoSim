# EoSim: Data flow

- Status: Proposed
- Last verified against: master at 03c8820
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Data objects and formats

| Object | Format and location | Producer | Consumer | Cross-repository contract |
| --- | --- | --- | --- | --- |
| Platform definition | YAML `eosim/platforms/<dir>/platform.yml`: `name`, `display_name`, `arch`, `engine`, `class`, `vendor`, `soc`, `repl`, `resc`, `qemu.machine`, `qemu.cpu`, `boot.kernel`, `boot.rootfs`, `boot.dtb`, `boot.firmware`, `boot.append`, `runtime.memory_mb`, `runtime.headless`, `runtime.uart`, `artifacts.log_dir`, `artifacts.trace_dir` (example [`eosim/platforms/arm64/platform.yml`](../../eosim/platforms/arm64/platform.yml); model [`eosim/core/platform.py`](../../eosim/core/platform.py); rules [`eosim/core/schema.py`](../../eosim/core/schema.py)). `boot.*`, `repl` and `resc` name files under `images/` or engine scripts that are not in the repository. `Platform.from_yaml` keeps only its dataclass fields (`repl` and `artifacts.*` are dropped); the CLI launchers read the raw YAML | Maintainers (hand-written) | Registry, CLI, MCP, REST, GUI | Target: derived from EC04 board facts with a board ID (ADR-206, EI34); today none |
| Platform checks | YAML `eosim/platforms/<dir>/tests.yml`: `name`, `platform`, `checks` (each `type` plus `value` or `seconds`), `artifacts.save_log`, `artifacts.junit` (46 platforms; example [`eosim/platforms/arm64/tests.yml`](../../eosim/platforms/arm64/tests.yml)). `artifacts.*` is not read by any code in `eosim/` | Maintainers | `eosim test` → [`eosim/tests/runner.py`](../../eosim/tests/runner.py) | Target: EC06 required versus advisory cases |
| Scenario | YAML `steps` list; step types `wait_for` (`pattern`), `assert_no` (`pattern`), `timing` (`max_seconds`), `count_matches` (`pattern`, `min_count`); for example [`tests/scenarios/full_boot.yml`](../../tests/scenarios/full_boot.yml) | Maintainers | [`eosim/tests/scenarios.py`](../../eosim/tests/scenarios.py) (no caller in `eosim/`) | None |
| Cluster definition | YAML `name`, `description`, `nodes` (`name`, `platform`, `role`), `links` (`type`, `from`, `to`) ([`examples/cluster-demo/cluster.yml`](../../examples/cluster-demo/cluster.yml)); [`eosim/core/cluster.py`](../../eosim/core/cluster.py) keeps node `name` and `platform`, drops `role`, and keeps `links` as a raw list | Maintainers | `Cluster.from_yaml` (no CLI caller) | None |
| Domain simulator state | In-memory `dict` returned by `BaseSimulator.get_state()`; scenarios selected by name ([`eosim/engine/native/simulators/__init__.py`](../../eosim/engine/native/simulators/__init__.py)) | Simulators | REST routes, GUI, `DigitalTwin.sync` | Target: simulated predictions kept apart from measured state (register I13) |
| Recorded network capture | pcap file read offline by `net_capture`, at most 1000 packets, summary without payloads ([`eosim/mcp/tools.py`](../../eosim/mcp/tools.py)) | Caller | MCP client | None |
| Firmware image | Binary or ELF passed with `--firmware` (CLI) or `firmware` (MCP) | User, or a build tool | Native VM `load_firmware`, QEMU arguments, OpenOCD flash | Target: EC05 task result from ebuild carries the image and fixture metadata (EI22) |
| Staged firmware | Copy under `out/firmware/<platform>/` plus `<image>.meta.json` with `platform`, `source` (absolute path), `size`, `sha256`, `staged_at` (UTC) | MCP `sim_flash` with `dry_run: false` ([`eosim/mcp/tools.py`](../../eosim/mcp/tools.py)) | MCP `sim_launch` | None |
| Run log | Text `out/logs/<platform>.log` (CLI); `out/logs/<platform>-<session_id>.log` (MCP) | `eosim run` launchers ([`eosim/cli/main.py`](../../eosim/cli/main.py)) | User, `console_tail` | None |
| Session record | JSON `out/logs/<platform>-<session_id>.session.json` with `session_id` (12 hex characters), `pid`, `platform`, `log_file`, `started_at`, `started_epoch` | MCP `sim_launch` | MCP `sim_status`, `console_tail`, `gpio_poke` | None |
| GPIO control events | JSON Lines `<platform>-<session_id>.gpio.jsonl`, one object per poke | MCP `gpio_poke` | No reader in `eosim/` at 03c8820 | None |
| `SimResult` | In-memory dataclass: `success`, `exit_code`, `stdout`, `stderr`, `log_file`, `duration_s`, `engine`, `platform`, `boot_detected`, `artifacts` ([`eosim/engine/backend.py`](../../eosim/engine/backend.py)) | Engine classes | `run_checks`, `collect_artifacts` | Target: basis of an EC06 receipt |
| Check results | In-memory `CheckResult(name, passed, message)` ([`eosim/tests/runner.py`](../../eosim/tests/runner.py)) | `run_checks` | `eosim test` output and exit code | None |
| Run report | JSON `<platform>-report.json` (platform, engine, success, boot_detected, duration_s, timestamp, artifacts) and JUnit XML ([`eosim/artifacts/manager.py`](../../eosim/artifacts/manager.py)) | `collect_artifacts()`, `generate_junit()`; no caller in `eosim/` outside this module at 03c8820 | Not wired to a command | Target: EC06 |
| Artifact manifest | JSON `<platform>-manifest.json` listing the strings `logs`, `traces`, `reports` and the package version | `eosim artifact` ([`eosim/cli/main.py`](../../eosim/cli/main.py)) | User | None; it records no run |
| Job record | JSON `<job_id>.json` (`job_id` UUID, `platform`, `engine`, `status`) in a caller-supplied directory ([`eosim/core/jobs.py`](../../eosim/core/jobs.py)) | `JobQueue`; no caller in `eosim/` at 03c8820 | — | None |
| Digital twin export | JSON `name` and the last 1000 history states ([`eosim/digital_twin/twin.py`](../../eosim/digital_twin/twin.py) `export_json`) | `DigitalTwin` (no CLI caller) | User | Target: register I13 desired, reported, predicted and measured state |
| Native VM result | In-memory `dict` with `success`, `reason`, `cycles` and related fields ([`eosim/engine/native/__init__.py`](../../eosim/engine/native/__init__.py)) | `VirtualMachine.run` | `_run_eosim`, `EoSimEngine` | None |
| Translations | JSON per locale ([`eosim/i18n/locales/`](../../eosim/i18n/locales/), 10 files) | Maintainers | `Translator` | None |
| Ecosystem report | In-memory `RepoTestResult` per repository with status PASS, FAIL, SKIP, ERROR or DEPS ([`eosim/integrations/ecosystem.py`](../../eosim/integrations/ecosystem.py)) | `eosim ecosystem` | User | None |
| CI artifacts | `test-results.xml`, `coverage.xml`, `htmlcov/`, Doxygen HTML, `dist/` ([`.github/workflows/ci.yml`](../../.github/workflows/ci.yml)) | CI | Reviewers | Target: CI artifacts are the short-term evidence store (EI18, `architecture.md` §11) |
| Release assets | Wheel and sdist, docs zip, `SHA256SUMS.txt`, `sbom.cdx.json`, `sbom.spdx.json`, `*.sig.bundle`, container image ([`.github/workflows/release.yml`](../../.github/workflows/release.yml)) | `release.yml` | PyPI, GitHub Releases, GHCR | Target: EC07 component release |

## Flow diagram

```mermaid
flowchart LR
  yaml["platform.yml + tests.yml"] --> reg["PlatformRegistry"]
  fw["firmware image"] --> run["eosim run (CLI launchers)"]
  fw --> flash["MCP sim_flash"]
  flash --> staged["out/firmware/PLATFORM + .meta.json (sha256)"]
  staged --> launch["MCP sim_launch"]
  launch -- "subprocess" --> run
  launch --> sess["session.json"]
  reg --> run
  reg --> test["eosim test"]
  run --> log["out/logs/*.log"]
  run --> exitc["exit code + PASSED / FAILED text"]
  test --> eng["get_engine().run()"]
  eng --> simres["SimResult (memory)"]
  simres --> checks["run_checks"]
  checks --> exitt["exit code + PASS / FAIL lines"]
  simres -. "library only, no CLI caller" .-> report["report.json / junit.xml"]
  report -. "target: EC06 receipt" .-> receipt["test receipt (not implemented)"]
```

## Persistence

- Everything EoSim writes at run time goes to the working directory under `out/` (`out/logs`, `out/firmware`, `out/artifacts`, `out/reports`) unless the caller passes another directory ([`eosim/cli/main.py`](../../eosim/cli/main.py), [`eosim/mcp/tools.py`](../../eosim/mcp/tools.py), [`eosim/artifacts/manager.py`](../../eosim/artifacts/manager.py)). There is no database.
- The REST API keeps simulations in a process-local dictionary ([`eosim/api/server.py`](../../eosim/api/server.py)); nothing persists across restarts.
- Generated outputs are committed at 03c8820: [`coverage.json`](../../coverage.json) (about 850 KB) and [`out/logs/stm32f4.log`](../../out/logs/stm32f4.log).
- Only the book and video artifacts set a retention period (`retention-days: 90` in [`book-build.yml`](../../.github/workflows/book-build.yml) and [`video-build.yml`](../../.github/workflows/video-build.yml)); the `ci.yml` uploads use the repository default.

## Provenance and evidence records produced

| Record | Status at 03c8820 | Design requirement |
| --- | --- | --- |
| EC06 test receipt | Not implemented. No component writes exact inputs (image digest, platform record digest), tool version, expected versus unexpected timeout, required versus advisory, or a pass, fail, blocked, not run, unsupported or cancelled result | ADR-208 rule 2; EC06 minimum semantics; EB:B11, EI04 |
| Input digest | Only MCP `sim_flash` records a sha256 of the staged image ([`eosim/mcp/tools.py`](../../eosim/mcp/tools.py)) | Receipts carry raw artifact digests (ADR-208 rule 2) |
| Engine identity | `SimResult.engine` names the engine class that ran; the CLI launchers print the engine but write it only to the console | Receipts name the emulated machine and tool version (EI22, EC06) |
| Release provenance | `release.yml` generates checksums, CycloneDX and SPDX SBOMs and Sigstore keyless signature bundles | EC07 component release record; ADR-205 keeps signing a separate authority |
| Evidence store | CI artifacts and release assets only | EI18 names store, retention and owner (`architecture.md` §11 "Evidence store") |

ADR-205 separates draft and evidence generation (no authorization needed) from signing; EoSim produces evidence and holds no signing authority (`architecture.md` §2).

## Flow-matrix rows

The baseline [flow matrix](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/baseline/flow-matrix.csv) defines flows F01 to F34 between zones Z0 to Z6 (ADR-207); F28 to F34 are forbidden. EoSim runs in Z5 (engineering and CI) and is called by Z3 agents. The rows below are the ones EoSim takes part in or must deny; the "Required authority" and "Negative acceptance" columns quote the matrix. All other rows are runtime flows between device and gateway units, which EoSim does not carry ([README traceability](README.md#design-flow-traceability)).

| Flow | Source to destination (class) | Required authority or constraint | Negative acceptance | EoSim part | Mechanism at 03c8820 |
| --- | --- | --- | --- | --- | --- |
| flow F24 | Z5 CI to Z5 independent signer (candidate/evidence) | "source digest, tests, role separation" | "unapproved candidate rejected; no key export" | Producer of test evidence that release intake reads | None. No receipt binds results to a source digest; release signing runs inside EoSim's own `release.yml` ([`.github/workflows/release.yml`](../../.github/workflows/release.yml)); placement decided under ADR-205 and EI06 |
| flow F28 | Z3 any to Z0 output/driver (forbidden) | DENY | "direct access negative test" | Must deny from its MCP tool surface | Structural: no module under [`eosim/mcp/`](../../eosim/mcp/) imports the HIL adapters; `sim_flash` stages a file under `out/firmware/`. No negative test |
| flow F30 | Z2 ordinary or Z3 any to Z4 activation/slot write (forbidden) | DENY | "no maintenance access without separate role" | Must deny from its MCP tool surface | Structural, as for flow F28. No negative test |
| flow F31 | Z5 coding agent or CI identity to Z5 production signing key (forbidden) | DENY | "attempt self-sign/self-approve rejected" | Must deny in its CI | No signing key in the repository; keyless signing in `release.yml` uses the workflow identity ([SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md#identities-keys-and-signing)). Whether that lane moves to the independent signer is decided under ADR-205 and EI06 |
| flow F32 | Z6 cloud/fleet to Z0 actuator (forbidden) | DENY | "remote command bypass fails" | Must deny from the REST API | Structural: routes reach only in-memory simulators ([`eosim/api/routes.py`](../../eosim/api/routes.py)). No negative test |
| flow F13 | Z3 agent/MCP adapter to Z2 workflowd (proposal) | "task, tool schema, budgets and caller identity" | "injection, undeclared tool, cancel/restart" | None: EoSim's MCP tools stay in Z5 | The schema part has an analogue: `_validate_schema` rejects arguments that do not match a tool's `inputSchema` ([`eosim/mcp/tools.py`](../../eosim/mcp/tools.py)). No row covers Z3 to Z5 tool calls (gap) |
| flow F20, F21 | Z4 updated to and from Z0 boot/update path (maintenance, result) | "independent verification, compatible safe maintenance state"; "actual slot/version/health trial result" | "interruption, denied mode, wrong board"; "restart or failure, reconcile then recover" | None: `eosim hil flash` is a bench path, not a Z4 unit | `OpenOCDManager.flash` ([`eosim/integrations/openocd.py`](../../eosim/integrations/openocd.py)); no target-ID readback or result record. No row covers bench programming (gap); EI21 and EC09 decide the owner |
| flow F27 | Z4 factory role to Z1 enrolment (provision, controlled fixture) | "device identity, approved lifecycle state, audit" | "duplicate/unauthorized enrollment" | None today; register HW30 (fixture and factory trace) names EoSim as co-owner | Not implemented |

```mermaid
flowchart LR
  subgraph Z3["Z3 agents"]
    agent["MCP client"]
  end
  subgraph Z5["Z5 engineering and CI"]
    mcp["eosim.mcp tools"]
    cli["eosim CLI and engines"]
    hil["eosim hil (bench)"]
    ci["CI: ci.yml, release.yml"]
    signer["independent signer (target)"]
  end
  subgraph bench["Bench hardware"]
    board["physical target"]
  end
  subgraph Z0["Z0 device controller and outputs"]
    out["output/driver"]
  end
  subgraph Z6["Z6 site, fleet, cloud"]
    cloud["remote client"]
  end
  agent -- "no flow-matrix row (gap)" --> mcp
  mcp --> cli
  hil -- "no flow-matrix row (gap)" --> board
  ci -. "flow F24 (target)" .-> signer
  agent -. "flow F28 DENY" .-x out
  cloud -. "flow F32 DENY" .-x out
  ci -. "flow F31 DENY: no production key" .-x signer
```

## Current state

- Run outcomes are expressed as process exit codes and console text, plus a free-form log; no structured, typed result leaves the process from `eosim run` or `eosim test`.
- The structured report and JUnit writers exist as library functions without a command that calls them.
- `eosim artifact` writes a manifest that does not refer to a run.
- No component emits a target capability record (EC02).
- Descriptors name boot images and Renode scripts that the repository does not contain, so every input image must come from the caller; there is no reader for an ebuild task result (EC05) that would supply it with its digest ([S03](COMPONENT-DESIGN.md#s03-platform-data-eosimplatforms)).
- EoSim takes part in no flow-matrix row as a producer today; its forbidden-flow denials are structural (module boundaries) and have no negative test.

## Target state (v10.2.1)

- Every run path (CLI, MCP, REST, HIL) emits an EC06 receipt with fixture and run IDs, exact inputs and digests, tool and emulator versions, environment, result class and logs; receipt schema validation runs in `ci.yml` (ADR-208 verification table; EB:B11; EI04).
- Receipts are labelled by evidence dimension (simulation versus hardware) and are never merged with other dimensions (ADR-208 rule 1; end-to-end flow stage 5).
- EoSim publishes EC02 capability records per platform and engine, consumed by ebuild (EB:B11).
- Platform descriptors carry board IDs resolving in ePhysicalAI-PCB-Hardware-Designs (ADR-206, EC04).
- Evidence store, retention and owner are named (EI18, EC06).
- EoSim consumes the EC05 task result from ebuild (image, digest, fixture metadata) for the ES02 fixture (EI22) and hands EC06 receipts to release intake (flow F24).
- Negative tests prove that no MCP tool or REST route reaches a physical target (flow F28, F30, F32; ADR-207 decision 2; EI14).

## Gaps

| Gap | Evidence | Design reference | Tracked by |
| --- | --- | --- | --- |
| EC06 test receipts are not implemented; no run path writes a typed result record | [`eosim/artifacts/manager.py`](../../eosim/artifacts/manager.py) (no caller), [`eosim/cli/main.py`](../../eosim/cli/main.py) (`run`, `test`, `artifact`) | EC06, ADR-208 rule 2 | EB:B11 ([EoSim#190](https://github.com/embeddedos-org/EoSim/issues/190)), EI04 ([EoSim#191](https://github.com/embeddedos-org/EoSim/issues/191)) |
| No EC02 target capability record; `eosim doctor` prints human-readable text with constant engine rows | [`eosim/cli/main.py`](../../eosim/cli/main.py) (`doctor`) | EC02 (EoSim listed as producer); EB:B11 capability negotiation | EB:B11 ([EoSim#190](https://github.com/embeddedos-org/EoSim/issues/190)); [EoSim#142](https://github.com/embeddedos-org/EoSim/issues/142) |
| Generated outputs are committed to Git | [`coverage.json`](../../coverage.json), [`out/logs/stm32f4.log`](../../out/logs/stm32f4.log) | ADR-208 rule 7 (large media not committed; evidence store) | [EoSim#193](https://github.com/embeddedos-org/EoSim/issues/193) (EI18 does not list EoSim) |
| The contract index does not list EoSim as an EC05 consumer, although EI22 requires the ebuild-to-EoSim connector to carry the built image and fixture metadata | Contract index row EC05; backlog EI22; no EC05 reader in `eosim/` | EC05, EI22, ADR-203 | tracked in [EoSim#193](https://github.com/embeddedos-org/EoSim/issues/193) |
| No flow-matrix row covers the Z3 agent to Z5 tool calls, the Z5 bench programming path or receipt hand-over that EoSim implements or must implement | [Flow-matrix rows](#flow-matrix-rows) above | Flow matrix; ADR-207 decision 2; EI14; EI21 | tracked in [EoSim#193](https://github.com/embeddedos-org/EoSim/issues/193) |
