# EoSim: Data flow

- Status: Proposed
- Last verified against: master at 03c8820
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Data objects and formats

| Object | Format and location | Producer | Consumer | Cross-repository contract |
| --- | --- | --- | --- | --- |
| Platform definition | YAML `eosim/platforms/<dir>/platform.yml`: `name`, `display_name`, `arch`, `engine`, `class`, `vendor`, `repl`, `resc`, `qemu.machine`, `qemu.cpu`, `boot.*`, `runtime.*` (example [`eosim/platforms/arm64/platform.yml`](../../eosim/platforms/arm64/platform.yml); model [`eosim/core/platform.py`](../../eosim/core/platform.py)) | Maintainers (hand-written) | Registry, CLI, MCP, REST | Target: derived from EC04 board facts with a board ID (ADR-206); today none |
| Platform checks | YAML `eosim/platforms/<dir>/tests.yml` with a `checks` list (46 platforms) | Maintainers | `eosim test` → [`eosim/tests/runner.py`](../../eosim/tests/runner.py) | None |
| Scenario | YAML, for example [`tests/scenarios/full_boot.yml`](../../tests/scenarios/full_boot.yml) | Maintainers | [`eosim/tests/scenarios.py`](../../eosim/tests/scenarios.py) | None |
| Firmware image | Binary or ELF passed with `--firmware` (CLI) or `firmware` (MCP) | User, or a build tool | Native VM `load_firmware`, QEMU arguments, OpenOCD flash | Target: EC05 task result from ebuild carries the image and fixture metadata (EI22) |
| Staged firmware | Copy under `out/firmware/<platform>/` plus `.meta.json` (sha256, size, staged_at) | MCP `sim_flash` with `dry_run: false` ([`eosim/mcp/tools.py`](../../eosim/mcp/tools.py)) | MCP `sim_launch` | None |
| Run log | Text `out/logs/<platform>.log` (CLI); `out/logs/<platform>-<session_id>.log` (MCP) | `eosim run` launchers ([`eosim/cli/main.py`](../../eosim/cli/main.py)) | User, `console_tail` | None |
| Session record | JSON `out/logs/<platform>-<session_id>.session.json` (session id, pid, platform, log file, start time) | MCP `sim_launch` | MCP `sim_status`, `console_tail`, `gpio_poke` | None |
| GPIO control events | JSON Lines `<platform>-<session_id>.gpio.jsonl` | MCP `gpio_poke` | A running session | None |
| `SimResult` | In-memory dataclass: `success`, `exit_code`, `stdout`, `stderr`, `log_file`, `duration_s`, `engine`, `platform`, `boot_detected`, `artifacts` ([`eosim/engine/backend.py`](../../eosim/engine/backend.py)) | Engine classes | `run_checks`, `collect_artifacts` | Target: basis of an EC06 receipt |
| Check results | In-memory `CheckResult(name, passed, message)` ([`eosim/tests/runner.py`](../../eosim/tests/runner.py)) | `run_checks` | `eosim test` output and exit code | None |
| Run report | JSON `<platform>-report.json` (platform, engine, success, boot_detected, duration_s, timestamp, artifacts) and JUnit XML ([`eosim/artifacts/manager.py`](../../eosim/artifacts/manager.py)) | `collect_artifacts()`, `generate_junit()`; no caller in `eosim/` outside this module at 03c8820 | Not wired to a command | Target: EC06 |
| Artifact manifest | JSON `<platform>-manifest.json` listing the strings `logs`, `traces`, `reports` and the package version | `eosim artifact` ([`eosim/cli/main.py`](../../eosim/cli/main.py)) | User | None; it records no run |
| Job record | JSON `<job_id>.json` in a caller-supplied directory ([`eosim/core/jobs.py`](../../eosim/core/jobs.py)) | `JobQueue`; no caller in `eosim/` at 03c8820 | — | None |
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

## Current state

- Run outcomes are expressed as process exit codes and console text, plus a free-form log; no structured, typed result leaves the process from `eosim run` or `eosim test`.
- The structured report and JUnit writers exist as library functions without a command that calls them.
- `eosim artifact` writes a manifest that does not refer to a run.
- No component emits a target capability record (EC02).

## Target state (v10.2.1)

- Every run path (CLI, MCP, REST, HIL) emits an EC06 receipt with fixture and run IDs, exact inputs and digests, tool and emulator versions, environment, result class and logs; receipt schema validation runs in `ci.yml` (ADR-208 verification table; EB:B11; EI04).
- Receipts are labelled by evidence dimension (simulation versus hardware) and are never merged with other dimensions (ADR-208 rule 1; end-to-end flow stage 5).
- EoSim publishes EC02 capability records per platform and engine, consumed by ebuild (EB:B11).
- Platform descriptors carry board IDs resolving in ePhysicalAI-PCB-Hardware-Designs (ADR-206, EC04).
- Evidence store, retention and owner are named (EI18, EC06).

## Gaps

| Gap | Evidence | Design reference | Tracked by |
| --- | --- | --- | --- |
| EC06 test receipts are not implemented; no run path writes a typed result record | [`eosim/artifacts/manager.py`](../../eosim/artifacts/manager.py) (no caller), [`eosim/cli/main.py`](../../eosim/cli/main.py) (`run`, `test`, `artifact`) | EC06, ADR-208 rule 2 | EB:B11 ([EoSim#190](https://github.com/embeddedos-org/EoSim/issues/190)), EI04 ([EoSim#191](https://github.com/embeddedos-org/EoSim/issues/191)) |
| No EC02 target capability record; `eosim doctor` prints human-readable text with constant engine rows | [`eosim/cli/main.py`](../../eosim/cli/main.py) (`doctor`) | EC02 (EoSim listed as producer); EB:B11 capability negotiation | EB:B11 ([EoSim#190](https://github.com/embeddedos-org/EoSim/issues/190)); [EoSim#142](https://github.com/embeddedos-org/EoSim/issues/142) |
| Generated outputs are committed to Git | [`coverage.json`](../../coverage.json), [`out/logs/stm32f4.log`](../../out/logs/stm32f4.log) | ADR-208 rule 7 (large media not committed; evidence store) | [EoSim#193](https://github.com/embeddedos-org/EoSim/issues/193) (EI18 does not list EoSim) |
