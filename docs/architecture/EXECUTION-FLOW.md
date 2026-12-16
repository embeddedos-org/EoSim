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
| [`release.yml`](../../.github/workflows/release.yml) | Yes | tag `v*`, dispatch | `validate` (unit tests), `build`, `docs`, `docker` (multi-arch push to GHCR and smoke test), `release` (checksums, SBOMs, cosign signing, GitHub release), `publish` (PyPI through OIDC, environment `pypi`). Every recorded tag run failed, v1.0.0 to v3.0.2 (EOSIM-01; `gh run list --workflow release.yml`) |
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

### Workflow commands

The commands each lane runs, from the workflow files at 03c8820:

| Workflow and job | Command | What a green result proves |
| --- | --- | --- |
| `ci.yml` `lint` | `ruff check eosim/ --output-format=github`; `ruff format --check eosim/` (ruff pinned `==0.16.9`) | Lint and format of `eosim/` only |
| `ci.yml` `test` | `pip install -e ".[dev]"`; `python -m pytest tests/unit/ -v --tb=short --junitxml=test-results.xml` on Ubuntu, Windows and macOS with Python 3.11, 3.12, 3.13 | Unit tests pass on the matrix |
| `ci.yml` `coverage` | `python -m pytest tests/unit/ --cov=eosim ... --cov-fail-under=70` | Line coverage of `tests/unit/` is at least 70 % |
| `ci.yml` `validate-platforms` | `python -m pytest tests/integration/test_platform_pipeline.py::TestPlatformValidation --no-cov`, then counts `platform.yml` files (error at 0, warning below 100) | Descriptor schema ([`eosim/core/schema.py`](../../eosim/core/schema.py)) |
| `ci.yml` `simulator-smoke` | Creates every `SIMULATOR_MAP` key with `SimulatorFactory` and ticks it 10 times | Simulators construct and tick without raising |
| `ci.yml` `build` | `python -m build`; `twine check dist/*` | Distribution metadata |
| `ci.yml` `ci-summary` | Gate step over `lint`, `test`, `coverage`, `validate-platforms`, `simulator-smoke`, `docs`, `security`, `build` | All needed jobs reported success |
| `pr-check.yml` `quick-check`, `coverage-gate`, `smoke` | `ruff check`; `python -m pytest tests/unit/ -x -q`; coverage gate; simulator construction with a stand-in VM | Subset of `ci.yml` on pull requests |
| `nightly.yml` `test`, `coverage`, `validate`, `report` (cron `0 2 * * *`) | `python -m pytest tests/ -v --tb=short --junitxml=test-results.xml` | All suites, including integration, functional, simulation and performance |
| `weekly.yml` `full-test`, `coverage`, `audit`, `docs-check`, `report` (cron `0 6 * * 1`) | `python -m pytest tests/ ...` and documentation checks | As nightly, plus documentation checks |
| `release.yml` `validate` | `python -m pytest tests/unit/ -v --tb=short -x --ignore=tests/unit/test_engines_and_integrations.py` | Unit tests except one module |
| `release.yml` `build`, `docs`, `docker`, `release`, `publish` | Build, Doxygen, multi-arch image push, checksums and SBOMs, keyless signing, GitHub release, PyPI publish in environment `pypi` | Not proven: every recorded tag run failed (EOSIM-01) |

None of these commands starts QEMU, Renode, OpenOCD or a physical target.

## Place in the design diagrams 05, 07 and 08

| Diagram | Node | EoSim's place | Current state |
| --- | --- | --- | --- |
| [`diagrams/05-build-dag.mmd`](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/diagrams/05-build-dag.mmd) | `VERIFY` "Declared test suites + artifact manifests", fed by `FW` (firmware native build) and feeding `REL` | Runs the declared simulation and HIL suites on the firmware that `FW` produced, and writes the manifest that `REL` consumes | Not implemented: no input from `FW` (no EC05 reader), and `eosim artifact` writes a manifest that names no run ([DATA-FLOW.md](DATA-FLOW.md#data-objects-and-formats)) |
| [`diagrams/07-update-feedback.mmd`](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/diagrams/07-update-feedback.mmd) | `TEST` "Build, affected tests and evidence in allowlisted workflows" between `PLAN` and `APPROVE` | Re-runs affected simulation tests for a changed plan and produces the evidence that `APPROVE` reviews | Partial: unit tests run in `ci.yml`; ten workflow files sit outside the allowlist; no evidence record |
| [`diagrams/08-qualification-lanes.mmd`](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/diagrams/08-qualification-lanes.mmd) | `B1` "EB:B04, EB:B05, EB:B07 + EI22: import, adapter, virtual MCU, DAG", then `REL` "EI06: independent tools release" and `E1` "G1-G2" | EI22 (virtual MCU chain) in `B1`; its own tool release in `REL` (EI06, EOSIM-01); EB:B11 at G1 inside `E1` | Not implemented: no real emulator boot job; release path not green |
| [`baseline/diagrams/07-engineering.mmd`](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/baseline/diagrams/07-engineering.mmd) | `V` "Review and CI tests", `H` "Physical board HIL and workload evidence" | `V`: simulation tests in CI; `H`: bench HIL evidence | `V` partial; `H` not implemented |

```mermaid
flowchart LR
  subgraph d05["Diagram 05 build DAG"]
    FW["FW: firmware native build (ebuild)"] --> VERIFY["VERIFY: declared test suites + artifact manifests"]
    VERIFY --> REL5["REL: release candidate + SBOM + provenance"]
  end
  subgraph d07["Diagram 07 update and feedback"]
    PLAN["PLAN: new plan and lock"] --> TEST["TEST: affected tests and evidence"]
    TEST --> APPROVE["APPROVE: review + signature"]
  end
  subgraph d08["Diagram 08 qualification lanes"]
    B1["B1: EB:B04, EB:B05, EB:B07 + EI22"] --> REL8["REL: EI06 tools release"]
    REL8 --> E1["E1: G1-G2 (EB:B11)"]
  end
  eosim["EoSim run paths"]
  FW -. "EC05 image (target, EI22)" .-> eosim
  eosim -. "EC06 receipt (target)" .-> VERIFY
  eosim -. "affected simulation tests" .-> TEST
  eosim -. "real emulator boot job (target)" .-> B1
```

## Place in the end-to-end flow

| Stage | EoSim's part (design) | Current state at 03c8820 |
| --- | --- | --- |
| 1, 2, 4 (ES02 virtual external MCU) | ebuild builds the pinned Zephyr fixture with `west build` and hands the image to EoSim (EI22, EB:B05) | No connector; see [DEPENDENCY-GRAPH.md](DEPENDENCY-GRAPH.md#gaps) |
| 5 Verification (EP5) | Owning repository for simulation, HIL adapters and receipts; `scheduled.yml` real-boot job and `ci.yml` inverted timeout test (EI04, EI22, EB:B11) | Unit tests and simulator smoke only; no real emulator job; receipts not implemented |
| 7 Release (EP6) | Green, tag-triggered release for the independent tool lane (ADR-204, EOSIM-01) | `release.yml` failing on every recorded tag run (v1.0.0 to v3.0.2) |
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
| Release path fails on every recorded tag run (v1.0.0 to v3.0.2); latest release v3.0.2 has no package, SBOM or signature assets | [`release.yml`](../../.github/workflows/release.yml); `gh run list --workflow release.yml`; `gh release view v3.0.2` | ADR-204 consequence, EOSIM-01 | EI06 ([ebuild#569](https://github.com/embeddedos-org/ebuild/issues/569)) |
| No ROS 2 workspace fixture; ROS 2 support is a bridge adapter tested without a ROS 2 workspace | [`eosim/integrations/ros2.py`](../../eosim/integrations/ros2.py), [`tests/unit/test_ros2_bridge.py`](../../tests/unit/test_ros2_bridge.py) | EB:B16 | EB:B16 ([ebuild#566](https://github.com/embeddedos-org/ebuild/issues/566)) |
