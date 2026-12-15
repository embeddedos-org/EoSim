# EoSim: Execution flow

- Status: Proposed
- Last verified against: master at 03c8820
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Entry points

| Entry point | Definition | Notes |
| --- | --- | --- |
| `eosim` command | `eosim = "eosim.cli.main:cli"` in [`pyproject.toml`](../../pyproject.toml) | Click group in [`eosim/cli/main.py`](../../eosim/cli/main.py) |
| `python -m eosim` | [`eosim/__main__.py`](../../eosim/__main__.py) | Same CLI; used by MCP `sim_launch` to spawn runs |
| `python -m eosim.mcp` | [`eosim/mcp/__main__.py`](../../eosim/mcp/__main__.py) | stdio MCP server; registry entry [`server.json`](../../server.json) |
| `eosim api`, `uvicorn eosim.api.server:app`, `python -m eosim.api.server` | [`eosim/cli/main.py`](../../eosim/cli/main.py) (`api_server`), [`eosim/api/server.py`](../../eosim/api/server.py) | Needs the `api` extra |
| `eosim gui [platform]` | [`eosim/gui/tk_app.py`](../../eosim/gui/tk_app.py) | Needs Tkinter |
| Container | `ENTRYPOINT ["eosim"]`, `CMD ["--help"]` in [`Dockerfile`](../../Dockerfile) | Health check runs `eosim doctor` |
| Library | `eosim.core`, `eosim.engine.backend`, `eosim.tests.runner` | See [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#public-interfaces) |

## Main sequence diagrams

### `eosim run` on a QEMU platform

```mermaid
sequenceDiagram
  participant U as User or CI
  participant CLI as eosim run
  participant REG as Registry (platform.yml)
  participant Q as qemu-system-ARCH
  U->>CLI: eosim run PLATFORM --firmware IMG --timeout N [--expect TEXT]
  CLI->>REG: find platform, read engine, arch, qemu.machine
  alt --dry-run
    CLI-->>U: print command, write DRY RUN log, exit 0
  else qemu not found
    CLI-->>U: "QEMU NOT INSTALLED", exit 2
  else qemu found
    CLI->>Q: subprocess.run(cmd, timeout=N)
    alt process exits
      Q-->>CLI: return code, output
      CLI-->>U: PASSED (rc 0 and expected text, if given) or FAILED, exit 0 or 1
    else timeout
      CLI-->>U: PASSED only if --expect text was printed, else TIMEOUT, exit 1
    end
  end
```

The Renode launcher (`_run_renode`) treats a timeout as a failure (exit 1). When the `renode` binary is not found it runs the native engine instead and prints that it is falling back ([`eosim/cli/main.py`](../../eosim/cli/main.py)). The native launcher (`_run_eosim`) passes only when the virtual machine halts; with no firmware it exits 2 ("NO FIRMWARE").

### `eosim test`

```mermaid
sequenceDiagram
  participant U as User
  participant CLI as eosim test
  participant E as get_engine() class
  participant R as run_checks
  U->>CLI: eosim test PLATFORM --timeout N
  CLI->>CLI: load tests.yml checks
  alt no checks
    CLI-->>U: "Result: 0/0 passed", exit 0
  else checks present
    CLI->>E: engine.run(platform, timeout)
    E-->>CLI: SimResult
    CLI->>R: run_checks(SimResult, checks)
    R-->>CLI: CheckResult list
    CLI-->>U: PASS / FAIL per check, exit 1 unless all pass
  end
```

`eosim test` reaches the engine classes in [`eosim/engine/backend.py`](../../eosim/engine/backend.py), whose timeout handling differs from the CLI launchers; see [ERROR-HANDLING.md](ERROR-HANDLING.md#current-state).

### MCP `sim_launch` with `dry_run: false`

```mermaid
sequenceDiagram
  participant A as MCP client
  participant S as eosim.mcp server
  participant T as tools.sim_launch
  participant P as python -m eosim run
  A->>S: tools/call sim_launch (with _meta)
  S->>S: validate arguments against inputSchema
  S->>T: sim_launch(platform, timeout, firmware, dry_run=false)
  T->>P: Popen detached, stdout to out/logs/PLATFORM-ID.log
  T->>T: write PLATFORM-ID.session.json
  T-->>S: plan + session_id + pid
  S-->>A: result (ok true)
  A->>S: tools/call sim_status / console_tail (session_id)
  S-->>A: running or exited, log tail
```

### `eosim hil flash`

```mermaid
sequenceDiagram
  participant U as Operator
  participant CLI as eosim hil flash
  participant O as OpenOCDManager
  participant B as Target via debug adapter
  U->>CLI: eosim hil flash IMG --adapter stlink --target stm32f4
  CLI->>O: flash(IMG, adapter, target)
  O->>B: OpenOCD program
  B-->>O: result
  O-->>CLI: ok true or false
  CLI-->>U: "Flash: PASSED" (exit 0) or "Flash: FAILED" / error (exit 1)
```

## Build, test and release flow

The organisation allowlist permits `ci.yml`, `pr-policy.yml`, `codeql.yml`, `scorecard.yml`, `scheduled.yml`, `release.yml` and `docs.yml` (end-to-end flow "CI lanes"; `.github` `governance/workflows.json`). EoSim has 14 workflow files at 03c8820:

| Workflow | Allowlisted | Trigger | Jobs and what they prove |
| --- | --- | --- | --- |
| [`ci.yml`](../../.github/workflows/ci.yml) | Yes | push (master, main, develop), pull request, dispatch | `lint` (ruff), `test` (unit tests, 3 OS by 3 Python), `coverage` (`--cov-fail-under=70` on `tests/unit/`), `validate-platforms`, `simulator-smoke` (10 ticks of every `SIMULATOR_MAP` entry), `docs` (Doxygen), `security`, `build` (sdist, wheel, `twine check`), `ci-summary` (fails unless every needed job succeeded). Run 49419927395 on 03c8820 concluded success |
| [`codeql.yml`](../../.github/workflows/codeql.yml) | Yes | push, pull request, schedule | CodeQL analysis |
| [`scorecard.yml`](../../.github/workflows/scorecard.yml) | Yes | schedule, push, dispatch | OSSF Scorecard |
| [`release.yml`](../../.github/workflows/release.yml) | Yes | tag `v*`, dispatch | `validate` (unit tests), `build`, `docs`, `docker` (multi-arch push to GHCR and smoke test), `release` (checksums, SBOMs, cosign signing, GitHub release), `publish` (PyPI through OIDC, environment `pypi`). Failed on every tag since v1.3.0 (EOSIM-01) |
| [`nightly.yml`](../../.github/workflows/nightly.yml) | No (belongs in `scheduled.yml`) | cron daily | `pytest tests/` (all suites), coverage, validation, report |
| [`weekly.yml`](../../.github/workflows/weekly.yml) | No (belongs in `scheduled.yml`) | cron weekly | Full tests, coverage, audit, docs check, report |
| [`pr-check.yml`](../../.github/workflows/pr-check.yml) | No (belongs in `ci.yml`) | pull request | Quick unit tests, coverage gate, smoke |
| [`auto-assign.yml`](../../.github/workflows/auto-assign.yml), [`linked-issue.yml`](../../.github/workflows/linked-issue.yml) | No (belong in `pr-policy.yml`) | pull request | Reviewer assignment; linked-issue policy (reusable workflow from `.github`) |
| [`book-build.yml`](../../.github/workflows/book-build.yml), [`video-build.yml`](../../.github/workflows/video-build.yml), [`deploy-pages.yml`](../../.github/workflows/deploy-pages.yml) | No (belong in `docs.yml`) | push, release, dispatch | Book PDF, promo video, GitHub Pages |
| [`server-json.yml`](../../.github/workflows/server-json.yml) | No (belongs in `ci.yml`) | push, pull request | MCP `server.json` validation (reusable workflow from `.github`) |
| [`sync-release-branch.yml`](../../.github/workflows/sync-release-branch.yml) | No (belongs in `release.yml`) | version tags | Moves the release branch to the tag commit |

`ci.yml` does not call the `.github` reusable workflow guard or approval gate at 03c8820. No workflow installs QEMU or Renode, and none runs `eosim run` or `eosim test` against a real emulator (search of `.github/workflows/` at 03c8820).

```mermaid
flowchart LR
  push["push / PR"] --> ci["ci.yml: lint, unit tests, coverage, platform validation, simulator smoke, build"]
  push --> side["pr-check, server-json, linked-issue, auto-assign (outside allowlist)"]
  cron["schedule"] --> sched["nightly.yml, weekly.yml (outside allowlist)"]
  tag["tag v*"] --> rel["release.yml: build, docs, docker, sign, publish"]
  tag --> sync["sync-release-branch.yml (outside allowlist)"]
  rel --> pypi["PyPI (OIDC)"]
  rel --> ghcr["GHCR image"]
  ci -. "target: real emulator boot job + receipt (EI22, ADR-208)" .-> receipt["EC06 receipt"]
```

## Place in the end-to-end flow

| Stage | EoSim's part (design) | Current state at 03c8820 |
| --- | --- | --- |
| 1, 2, 4 (ES02 virtual external MCU) | ebuild builds the pinned Zephyr fixture with `west build` and hands the image to EoSim (EI22, EB:B05) | No connector; see [DEPENDENCY-GRAPH.md](DEPENDENCY-GRAPH.md#gaps) |
| 5 Verification (EP5) | Owning repository for simulation, HIL adapters and receipts; `scheduled.yml` real-boot job and `ci.yml` inverted timeout test (EI04, EI22, EB:B11) | Unit tests and simulator smoke only; no real emulator job; receipts not implemented |
| 7 Release (EP6) | Green, tag-triggered release for the independent tool lane (ADR-204, EOSIM-01) | `release.yml` failing on every tag since v1.3.0 |
| 8 Factory and provisioning | Bench HIL programming path; one programming owner chosen under EI21 | `eosim hil flash` exists ([`eosim/cli/main.py`](../../eosim/cli/main.py)) |
| 12 Feedback and change | Claims follow evidence (EI16, EOSIM-04); architecture set (EI17) | This set; claims gaps listed in [SYSTEM-OVERVIEW.md](SYSTEM-OVERVIEW.md#gaps) and [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#gaps) |

## Current state

- Every CI-proven behaviour is host-side: unit tests (with substituted subprocess calls for QEMU and Renode), platform YAML validation, simulator ticks and packaging.
- Nightly and weekly runs execute all test directories (`tests/`), including [`tests/integration/`](../../tests/integration/), [`tests/simulation/`](../../tests/simulation/), [`tests/functional/`](../../tests/functional/) and [`tests/performance/`](../../tests/performance/); none of these installs an emulator in the workflow.
- Ten of fourteen workflow files are outside the organisation allowlist.

## Target state (v10.2.1)

- `scheduled.yml` holds a job that installs `qemu-system` (or Renode), boots one real image, names the emulated machine and records an EC06 receipt (ADR-208 verification table; EI04; EI22).
- `ci.yml` holds the unit test proving an unexpected timeout in either engine backend yields a non-pass receipt, and receipt schema validation (ADR-208 verification table).
- `scheduled.yml` boots the EnviroSense virtual target built by ebuild and produces a non-dry-run receipt (ADR-209 verification table).
- All jobs live in the seven allowlisted files under the reusable workflow guard and approval gate; required jobs have no `continue-on-error` and do not mask failures (ADR-208 rule 5; EI18).
- `release.yml` publishes only from a green run, with a tag-equals-version check (EI06, ADR-204).
- One ROS 2 workspace fixture runs for the enterprise runner and robotics item (EB:B16, G9).

## Gaps

| Gap | Evidence | Design reference | Tracked by |
| --- | --- | --- | --- |
| No workflow installs QEMU or Renode or boots a real image; no `scheduled.yml` | [`.github/workflows/`](../../.github/workflows/) (no match for `qemu-system`, `renode`, `eosim run`, `eosim test`) | EI22, ADR-208 and ADR-209 verification tables, ES02 | EI22 ([ebuild#572](https://github.com/embeddedos-org/ebuild/issues/572)); EB:B11 ([EoSim#190](https://github.com/embeddedos-org/EoSim/issues/190)) |
| Ten workflow files outside the allowlist; `ci.yml` calls neither the workflow guard nor the approval gate | [`.github/workflows/`](../../.github/workflows/) | End-to-end flow "CI lanes"; ADR-208 rule 5; EI18 | [EoSim#186](https://github.com/embeddedos-org/EoSim/issues/186) |
| Release path fails on every tag since v1.3.0; latest release v3.0.2 has no package, SBOM or signature assets | [`release.yml`](../../.github/workflows/release.yml); `gh run list --workflow release.yml`; `gh release view v3.0.2` | ADR-204 consequence, EOSIM-01 | EI06 ([ebuild#569](https://github.com/embeddedos-org/ebuild/issues/569)) |
| No ROS 2 workspace fixture; ROS 2 support is a bridge adapter tested without a ROS 2 workspace | [`eosim/integrations/ros2.py`](../../eosim/integrations/ros2.py), [`tests/unit/test_ros2_bridge.py`](../../tests/unit/test_ros2_bridge.py) | EB:B16 | EB:B16 ([ebuild#566](https://github.com/embeddedos-org/ebuild/issues/566)) |
