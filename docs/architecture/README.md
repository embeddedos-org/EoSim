# EoSim: Architecture document set

- Status: Proposed
- Last verified against: master at 03c8820
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

This directory is the architecture document set for EoSim, written to the organisation [architecture template](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/architecture-template.md). The [adoption map](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/adoption-map.md) assigns EoSim the **full set** (EI17). The adoption map names no specific `architecture.md` section as a seed for EoSim; this set therefore takes its target statements from the EoSim row of the repository ownership table ([architecture.md §2](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/architecture.md#2-repository-and-artifact-ownership)), the evidence rules in [architecture.md §11](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/architecture.md#11-evidence-and-lts-across-the-ecosystem) and stage 5 of the [end-to-end flow](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/end-to-end-flow.md).

The older single-file overview [`docs/architecture.md`](../architecture.md) predates this set and is superseded by it; it and the other design notes in the repository are reconciled under [Repository-local ADRs and design documents](#repository-local-adrs-and-design-documents).

## Role in the ecosystem

EoSim owns **simulation and hardware-in-the-loop (HIL) integration** (adoption map row "Simulation and HIL integration"). In the engineering planes of [ADR-201](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-201-engineering-planes-separate-from-runtime-layers.md) it is the simulation owner in **EP5 Verification**; it is an engineering dependency, not a runtime layer (L1 to L10) artifact. In the trust-zone model of ADR-207 it sits in **Z5** (engineering, CI, simulation and offline signing).

| Field | Value (target, from `architecture.md` §2) |
| --- | --- |
| Authoritative responsibility | Simulator and lab adapters, SIL, emulation, co-simulation, HIL, test receipts, faults |
| Explicitly not owned | Signing; promoting a mock or timeout to a hardware pass |
| Current state recorded by the design | Ships a stdio MCP server (8 tools), REST/WebSocket API and `hil flash`; test receipts not implemented; fault injection only in the BCI simulator; QEMU and Renode not exercised for real in CI; engine-backend timeout counts as success (M04) |

What the repository holds at 03c8820 (details in [SYSTEM-OVERVIEW.md](SYSTEM-OVERVIEW.md) and [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md)):

- a Python package `embeddedos-eosim` ([`pyproject.toml`](../../pyproject.toml)) with the `eosim` Click CLI ([`eosim/cli/main.py`](../../eosim/cli/main.py));
- a YAML platform registry of 161 platform definitions ([`eosim/platforms/`](../../eosim/platforms/)): 147 native-engine, 10 QEMU, 4 Renode;
- engine backends ([`eosim/engine/backend.py`](../../eosim/engine/backend.py)), a native behavioural engine ([`eosim/engine/native/`](../../eosim/engine/native/)) and QEMU protocol clients ([`eosim/engine/qemu/`](../../eosim/engine/qemu/));
- a stdio MCP server ([`eosim/mcp/`](../../eosim/mcp/)), an optional FastAPI REST and WebSocket API ([`eosim/api/`](../../eosim/api/)) and OpenOCD-based HIL helpers ([`eosim/integrations/openocd.py`](../../eosim/integrations/openocd.py), [`eosim/integrations/hil_session.py`](../../eosim/integrations/hil_session.py));
- 14 workflow files under [`.github/workflows/`](../../.github/workflows/).

```mermaid
flowchart LR
  ebuild["ebuild (EP0-EP6 control plane)"] -. "target: image + fixture metadata (EI22)" .-> eosim["EoSim (EP5 verification, Z5)"]
  eosim --> engines["QEMU / Renode / native engine"]
  eosim --> hil["HIL: OpenOCD + serial"]
  eosim -. "target: test receipts (EC06)" .-> reviewers["release reviewers / embeddedos-stack / portals"]
  agents["MCP clients (agents)"] --> eosim
```

## Audited maturity

**Alpha** (Phase 1 audit, 2026-12-15, as printed in the adoption map). The audit IDs the adoption map prints for EoSim are M04, EOSIM-01 and EOSIM-04. The repository's own status statements say "Beta" ([`README.md`](../../README.md) section "Status"; classifier `Development Status :: 4 - Beta` in [`pyproject.toml`](../../pyproject.toml)); the mismatch is a claims gap tracked by EI16 (see [SYSTEM-OVERVIEW.md](SYSTEM-OVERVIEW.md#gaps)).

## Document index

| File | Content |
| --- | --- |
| [SYSTEM-OVERVIEW.md](SYSTEM-OVERVIEW.md) | Purpose, scope, context, build and deployment targets |
| [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md) | Components, one subsection for each of the 32 subsystems, public interfaces (CLI, MCP, REST, WebSocket, HIL), extension points |
| [DATA-FLOW.md](DATA-FLOW.md) | Platform records, firmware, logs, session records, manifests, evidence, flow-matrix rows |
| [DEPENDENCY-GRAPH.md](DEPENDENCY-GRAPH.md) | Python and external-tool dependencies, organisation repositories, licences |
| [EXECUTION-FLOW.md](EXECUTION-FLOW.md) | Entry points, run and test sequences, CI and release, place in diagrams 05, 07 and 08, end-to-end stages |
| [ERROR-HANDLING.md](ERROR-HANDLING.md) | Exit codes, timeouts, pass, fail and not-run semantics (ADR-208) |
| [SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md) | Assets, trust boundaries, zones, forbidden flows to deny, controls present and controls required |

### Subsystem coverage

Rule 9 coverage table. Subsystems are the top-level source packages and document collections listed by `git ls-files` at 03c8820 (nothing is vendored; `coverage.json` and `out/` are generated and listed as S32). "Design status" says whether the organisation design places the subsystem.

| ID | Subsystem | Path | Where described | Design status |
| --- | --- | --- | --- | --- |
| S01 | CLI | `eosim/cli/` | [COMPONENT-DESIGN S01](COMPONENT-DESIGN.md#s01-cli-eosimcli), [EXECUTION-FLOW](EXECUTION-FLOW.md#entry-points), [ERROR-HANDLING](ERROR-HANDLING.md#cli-exit-codes) | Placed: Simulation/HIL cluster |
| S02 | Core model | `eosim/core/` | [COMPONENT-DESIGN S02](COMPONENT-DESIGN.md#s02-core-model-eosimcore), [DATA-FLOW](DATA-FLOW.md#data-objects-and-formats) | Placed: register L01; EC04 consumer |
| S03 | Platform data | `eosim/platforms/` | [COMPONENT-DESIGN S03](COMPONENT-DESIGN.md#s03-platform-data-eosimplatforms), [DATA-FLOW](DATA-FLOW.md#data-objects-and-formats) | Placed: register L01; ADR-206; EI34 |
| S04 | Engine backends | `eosim/engine/backend.py`, `eosim/engine/peripherals.py` | [COMPONENT-DESIGN S04](COMPONENT-DESIGN.md#s04-engine-backends-eosimenginebackendpy), [ERROR-HANDLING](ERROR-HANDLING.md#engine-classes) | Placed: Simulation/HIL cluster; EI04 |
| S05 | Native engine | `eosim/engine/native/` (cpu, memory, bus, peripherals) | [COMPONENT-DESIGN S05](COMPONENT-DESIGN.md#s05-native-engine-eosimenginenative) | Placed: Simulation/HIL cluster; EC04 consumer |
| S06 | Domain simulators | `eosim/engine/native/simulators/` | [COMPONENT-DESIGN S06](COMPONENT-DESIGN.md#s06-domain-simulators-eosimenginenativesimulators) | Placed: Simulation/HIL cluster; EB:B11 fault injection |
| S07 | QEMU protocol clients | `eosim/engine/qemu/` | [COMPONENT-DESIGN S07](COMPONENT-DESIGN.md#s07-qemu-protocol-clients-eosimengineqemu) | Placed: register S2-24, S2-25 |
| S08 | Runtime checks and scenarios | `eosim/tests/` | [COMPONENT-DESIGN S08](COMPONENT-DESIGN.md#s08-runtime-checks-and-scenarios-eosimtests), [ERROR-HANDLING](ERROR-HANDLING.md#checks) | Placed: register F07; EC06 |
| S09 | Artifacts | `eosim/artifacts/` | [COMPONENT-DESIGN S09](COMPONENT-DESIGN.md#s09-artifacts-eosimartifacts), [DATA-FLOW](DATA-FLOW.md#provenance-and-evidence-records-produced) | Placed: EC06 producer (target) |
| S10 | MCP server | `eosim/mcp/`, `server.json` | [COMPONENT-DESIGN S10](COMPONENT-DESIGN.md#s10-mcp-server-eosimmcp), [SECURITY-ARCHITECTURE](SECURITY-ARCHITECTURE.md#trust-boundaries-and-zones) | Placed: `architecture.md` §2; EI14; EI29 |
| S11 | REST and WebSocket API | `eosim/api/` | [COMPONENT-DESIGN S11](COMPONENT-DESIGN.md#s11-rest-and-websocket-api-eosimapi) | Placed: `architecture.md` §2; EI29 |
| S12 | HIL adapters | `eosim/integrations/` (`openocd.py`, `serial_bridge.py`, `hil_session.py`) | [COMPONENT-DESIGN S12](COMPONENT-DESIGN.md#s12-hil-adapters-eosimintegrations), [EXECUTION-FLOW](EXECUTION-FLOW.md#eosim-hil-flash) | Placed: register F08, L06, L11, HW30; EI21 |
| S13 | External simulator bridges | `eosim/integrations/` (11 adapters) | [COMPONENT-DESIGN S13](COMPONENT-DESIGN.md#s13-external-simulator-bridges-eosimintegrations) | Placed: Simulation/HIL cluster (co-simulation); EB:B16 |
| S14 | EoS and ecosystem runners | `eosim/integrations/` (`eos_runner.py`, `ecosystem.py`) | [COMPONENT-DESIGN S14](COMPONENT-DESIGN.md#s14-eos-and-ecosystem-runners-eosimintegrations) | Not placed (gap) |
| S15 | Analysis helpers | `eosim/analysis/` | [COMPONENT-DESIGN S15](COMPONENT-DESIGN.md#s15-analysis-helpers-eosimanalysis) | Placed: register L05, E07 (not implemented); EI16 |
| S16 | GUI | `eosim/gui/` | [COMPONENT-DESIGN S16](COMPONENT-DESIGN.md#s16-gui-eosimgui) | Not placed (EoStudio is the named IDE) |
| S17 | Digital twin | `eosim/digital_twin/` | [COMPONENT-DESIGN S17](COMPONENT-DESIGN.md#s17-digital-twin-eosimdigital_twin) | Placed: register I13, S2-63 (partial) |
| S18 | Code generation | `eosim/codegen/` | [COMPONENT-DESIGN S18](COMPONENT-DESIGN.md#s18-code-generation-eosimcodegen) | Not placed (ADR-206 driver home is eos) |
| S19 | Network topology | `eosim/network/` | [COMPONENT-DESIGN S19](COMPONENT-DESIGN.md#s19-network-topology-eosimnetwork) | Placed: register V1038 (not implemented) |
| S20 | Translations | `eosim/i18n/` | [COMPONENT-DESIGN S20](COMPONENT-DESIGN.md#s20-translations-eosimi18n) | Not applicable |
| S21 | Plugins | `eosim/plugins/` | [COMPONENT-DESIGN S21](COMPONENT-DESIGN.md#s21-plugins-eosimplugins), [SECURITY-ARCHITECTURE](SECURITY-ARCHITECTURE.md#trust-boundaries-and-zones) | Placed: `architecture.md` §5.2 engineering path |
| S22 | Environment configuration | `eosim/config/` | [COMPONENT-DESIGN S22](COMPONENT-DESIGN.md#s22-environment-configuration-eosimconfig) | Not placed (gap, with S26 and S27) |
| S23 | Test suites | `tests/` | [COMPONENT-DESIGN S23](COMPONENT-DESIGN.md#s23-test-suites-tests), [EXECUTION-FLOW](EXECUTION-FLOW.md#build-test-and-release-flow) | Placed: register F07; ADR-208 verification table |
| S24 | CI workflows | `.github/workflows/` | [COMPONENT-DESIGN S24](COMPONENT-DESIGN.md#s24-ci-workflows-githubworkflows), [EXECUTION-FLOW](EXECUTION-FLOW.md#build-test-and-release-flow) | Placed: end-to-end flow "CI lanes"; EI18 |
| S25 | Packaging, container, task runner | `pyproject.toml`, `Dockerfile`, `docker-compose.yml`, `Makefile`, `server.json`, `run_all_tests.py` | [COMPONENT-DESIGN S25](COMPONENT-DESIGN.md#s25-packaging-container-and-task-runner), [DEPENDENCY-GRAPH](DEPENDENCY-GRAPH.md#build-and-runtime-dependencies) | Placed: EC07; EI06 |
| S26 | Enterprise deployment templates | `enterprise/` | [COMPONENT-DESIGN S26](COMPONENT-DESIGN.md#s26-enterprise-deployment-templates-enterprise), [SYSTEM-OVERVIEW](SYSTEM-OVERVIEW.md#deployment-or-build-targets) | Not placed (gap) |
| S27 | Client shells | `extension/`, `mobile/`, `android/`, `ios/` | [COMPONENT-DESIGN S27](COMPONENT-DESIGN.md#s27-client-shells-extension-mobile-android-ios) | Not placed (gap) |
| S28 | Documentation collection | `docs/`, `mkdocs.yml` | [COMPONENT-DESIGN S28](COMPONENT-DESIGN.md#s28-documentation-collection-docs), [design documents below](#repository-local-adrs-and-design-documents) | Placed: EI16, EI17 |
| S29 | Agent process documents and skills | `.ai/`, `AGENTS.md`, `CLAUDE.md`, process files, `skills/`, `llms.txt`, `llms-full.txt` | [COMPONENT-DESIGN S29](COMPONENT-DESIGN.md#s29-agent-process-documents-and-skills) | Placed: ADR-205; EI14 |
| S30 | Examples | `examples/` | [COMPONENT-DESIGN S30](COMPONENT-DESIGN.md#s30-examples-examples) | Not applicable |
| S31 | Promotional media | `promo/` | [COMPONENT-DESIGN S31](COMPONENT-DESIGN.md#s31-promotional-media-promo) | Not applicable |
| S32 | Committed generated outputs | `coverage.json`, `out/logs/` | [COMPONENT-DESIGN S32](COMPONENT-DESIGN.md#s32-committed-generated-outputs), [DATA-FLOW](DATA-FLOW.md#persistence) | Placed: ADR-208 rule 7; EI18 |

## Design-flow traceability

Rule 8 table. Sources: [component catalog](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/baseline/component-catalog.md), [capability register](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/baseline/capability-register.md) (entries whose owner field names EoSim; the [crosswalk](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/crosswalk.md) lists no historical name for EoSim), [flow matrix](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/baseline/flow-matrix.csv), the ecosystem diagrams, the [end-to-end flow](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/end-to-end-flow.md) and the [contract index](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/contracts/contract-index.csv). Register IDs are written bare (F07); flow-matrix rows are written "flow F24". Keyword matches that did not survive checking: H11 (owner eos-aero domain), HW23 (owner hardware research) and V1013 (owner eAI/eDB) mention simulation but do not name EoSim, so they are not rows.

```mermaid
flowchart LR
  cat["Catalog: Simulation/HIL"] --> eosim["EoSim"]
  reg["Register: F07, F08, L01, L11, E07, L05, L06, I13, HW30, AO08, V1027, V1038, S2-06, S2-23, S2-24, S2-25, S2-63"] --> eosim
  eosim --> s5["Stage 5, node S5 of diagram 00"]
  eosim --> ec06["EC06 test receipt (not implemented)"]
  ec05["EC05 task result (target, EI22)"] -.-> eosim
  ec04["EC04 HSI (target)"] -.-> eosim
  eosim -. "flow F24: evidence into release intake (target)" .-> signer["Z5 independent signer"]
```

| Kind | Design item | EoSim role | Status | Evidence or reason |
| --- | --- | --- | --- | --- |
| Catalog cluster | Simulation/HIL (EoSim with ePhysicalAI-PCB-Hardware-Designs): "models/fixtures/test vectors -> scope-labeled evidence"; acceptance "actual hardware for HIL, calibration and fidelity" | Implementation home | Partial | Models exist ([`eosim/engine/native/simulators/`](../../eosim/engine/native/simulators/), [`eosim/platforms/`](../../eosim/platforms/)); scope-labelled evidence (EC06) is not implemented; no calibration or fidelity record |
| Catalog cluster | Build/SDK/CI (ebuild, .github, EoStudio) | Consumer only | Not applicable | EoSim calls `.github` reusable workflows ([`linked-issue.yml`](../../.github/workflows/linked-issue.yml), [`server-json.yml`](../../.github/workflows/server-json.yml)); it owns no build orchestration |
| Catalog service family | F developer infrastructure (ebuild, EoSim, .github) | Co-home | Partial | Test and simulation tooling ([S01](COMPONENT-DESIGN.md#s01-cli-eosimcli) to [S10](COMPONENT-DESIGN.md#s10-mcp-server-eosimmcp)); no receipts |
| Catalog service family | L hardware (ePhysicalAI-PCB-Hardware-Designs, epu, eFPGA, eos, EoSim) | Co-home for HIL | Partial | [S12](COMPONENT-DESIGN.md#s12-hil-adapters-eosimintegrations); no fixture, calibration or receipt |
| Register | F07 eTest, test orchestration (EoSim + .github + component tests, G0) | Co-owner | Partial | Non-empty suites run in [`ci.yml`](../../.github/workflows/ci.yml) job `test`; negative tests exist ([`tests/unit/test_backend_engines.py`](../../tests/unit/test_backend_engines.py)); evidence is not tied to commit and profile by a receipt |
| Register | F08 eHIL, hardware-in-loop testing (EoSim + hardware lab, G1) | Co-owner | Partial | `eosim hil` and `HILSession` ([S12](COMPONENT-DESIGN.md#s12-hil-adapters-eosimintegrations)); hardware revision, instrumentation and outcome are not recorded separately from emulation |
| Register | L01 eBSP, board support manager (eos/boards; EoSim; hardware lab, G1) | Co-owner | Partial | 161 descriptors ([S03](COMPONENT-DESIGN.md#s03-platform-data-eosimplatforms)); the register says a descriptor alone does not qualify a BSP; no board boot evidence |
| Register | L11 eBoardTest, hardware test automation (EoSim + ebuild + hardware lab, G1) | Co-owner | Not implemented | No automated on-board test with fixture, software and board identities; only manual `eosim hil` commands |
| Register | E07 ePerf, performance monitoring (eos instrumentation; EoSim/lab, G2) | Co-owner | Not implemented | `WCETAnalyzer` computes from declared cycles ([`eosim/analysis/timing.py`](../../eosim/analysis/timing.py)); nothing is measured against target budgets |
| Register | L05 ePowerProfile, power profiling (eos/power; EoSim/lab, G2) | Co-owner | Not implemented | `PowerAnalyzer.measure` multiplies declared voltage and current ([`eosim/analysis/power.py`](../../eosim/analysis/power.py)); no board measurement |
| Register | L06 eHWDiag, hardware diagnostics (eos diagnostics; EoSim/lab, G1) | Co-owner | Partial | Register and memory reads through GDB ([`eosim/integrations/hil_session.py`](../../eosim/integrations/hil_session.py)); no peripheral, reset-cause or fault diagnostic suite |
| Register | I13 eDigitalTwin, digital twin platform (eDB + EoSim models + eFleet, G9) | Co-owner (models) | Partial | [`eosim/digital_twin/twin.py`](../../eosim/digital_twin/twin.py) mirrors a simulator; no desired, reported, predicted and measured distinction |
| Register | HW30 board test, fixture and factory trace (ePhysicalAI-PCB-Hardware-Designs/EoSim, G7, X4) | Co-owner | Not implemented | No fixture, calibrated instrument or factory trace record in the repository |
| Register | AO08 continuous controlled threat validation (eSec/EoSim, G7, G9) | Co-owner | Not implemented | No authorised-fixture validation lane; the cybersecurity simulator is a domain model ([`eosim/engine/native/simulators/cybersecurity.py`](../../eosim/engine/native/simulators/cybersecurity.py)) |
| Register | V1027 competitive benchmark discipline (architecture/EoSim, G0, G6) | Co-owner | Not implemented | No matched benchmark; [`tests/performance/test_performance_benchmarks.py`](../../tests/performance/test_performance_benchmarks.py) times EoSim itself; the "250+ industry tools" statement in [`eosim/__init__.py`](../../eosim/__init__.py) has no benchmark (EI16) |
| Register | V1038 token reduction and network comparison (eAI/eNet/EoSim, G5) | Co-owner | Not implemented | [`eosim/network/topology.py`](../../eosim/network/topology.py) is a model; no matched HTTP and MQTT workload comparison |
| Register | S2-06 eObserve (aggregate; EoSim/lab through E07) | Co-owner of the E07 part | Not implemented | Follows E07 |
| Register | S2-23 eTest (aggregate of F07, F08) | Co-owner | Partial | Follows F07 and F08 |
| Register | S2-24 eDebug (aggregate of B07, E06, L06; EoSim/lab through L06) | Co-owner of the L06 part | Partial | GDB and QMP clients ([`eosim/engine/qemu/`](../../eosim/engine/qemu/)), `eosim hil monitor`; bench scope only |
| Register | S2-25 eTrace (aggregate of E03, E07; EoSim/lab through E07) | Co-owner of the E07 part | Partial | Native CPU `trace_log` ([`eosim/engine/native/cpu/__init__.py`](../../eosim/engine/native/cpu/__init__.py)); no target profiling |
| Register | S2-63 eDigitalTwin (aggregate of I13, B06, I07) | Co-owner of the I13 part | Partial | Follows I13 |
| Flow | flow F24 Z5 CI to Z5 independent signer (candidate/evidence; "source digest, tests, role separation") | Produces test evidence for release intake | Not implemented | No receipt to hand over ([DATA-FLOW.md](DATA-FLOW.md#flow-matrix-rows)) |
| Flow | flow F25 Z5 independent signer to Z6 artifact service | None | Not applicable | EoSim is not a signer (`architecture.md` §2) |
| Flow | flow F13 Z3 agent/MCP adapter to Z2 workflowd | None at runtime | Not applicable | EoSim's MCP server is an engineering-plane tool; its tools reach no Z2 runtime unit ([S10](COMPONENT-DESIGN.md#s10-mcp-server-eosimmcp)). No flow-matrix row covers a Z3 agent calling a Z5 engineering tool (gap) |
| Flow | flow F28 (forbidden) Z3 any to Z0 output/driver | Must deny for its agent tools | Partial | No module under `eosim/mcp/` or `eosim/api/` imports the HIL adapters; `sim_flash` stages a file only; no negative test ([SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md#forbidden-flows-to-deny)) |
| Flow | flow F30 (forbidden) Z2 ordinary or Z3 any to Z4 activation/slot write | Must deny for its agent tools | Partial | Same structural separation as flow F28; no negative test |
| Flow | flow F31 (forbidden) Z5 coding agent or CI identity to production signing key | Must deny | Required control | No signing key material in the repository ([SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md#identities-keys-and-signing)); signing placement is decided under ADR-205 and EI06 |
| Flow | flow F32 (forbidden) Z6 cloud/fleet to Z0 actuator | Must deny for the REST API | Partial | REST routes reach only in-memory simulators ([`eosim/api/routes.py`](../../eosim/api/routes.py)); no negative test |
| Flow | flow F29, F33, F34 (forbidden) | None | Not applicable | EoSim holds no keys or audit log, hosts no model worker and has no MQTT client (MQTT appears only as simulated state in [`eosim/engine/native/simulators/iot.py`](../../eosim/engine/native/simulators/iot.py)) |
| Flow | flow F20, F21, F27 (Z4 maintenance and factory programming) | Bench programming path (`eosim hil flash`) is related but is not a Z4 unit | Not applicable | EI21 chooses one programming owner; the flow matrix has no row for bench programming from Z5 (gap) |
| Flow | flow F01 to F12, F14 to F19, F22, F23, F26 (runtime flows) | None | Not applicable | Runtime-plane flows; domain simulators model devices but carry no runtime flow |
| Diagram | `diagrams/00-end-to-end-flow.mmd` node `S5` "5 Verification EP5: native tests, EoSim, HIL, typed receipts" and gate `EV` | Named actor | Partial | No typed receipt reaches gate `EV` ([EXECUTION-FLOW.md](EXECUTION-FLOW.md#place-in-the-end-to-end-flow)) |
| Diagram | `diagrams/01-ecosystem.mmd` node `EVID` "Verify: hardware receipts, native tests, EoSim and HIL" | Named actor | Partial | As above |
| Diagram | `diagrams/02-ownership-and-dependencies.mmd` node `SIM` "EoSim and owner test tools" (edges `BUILD --> SIM --> REV`) | Named node | Partial | No `BUILD --> SIM` connector (EI22) |
| Diagram | `diagrams/05-build-dag.mmd` node `VERIFY` "Declared test suites + artifact manifests" | Implied (EoSim not named) | Not implemented | No artifact manifest bound to a run ([EXECUTION-FLOW.md](EXECUTION-FLOW.md#place-in-the-design-diagrams-05-07-and-08)) |
| Diagram | `diagrams/07-update-feedback.mmd` node `TEST` "Build, affected tests and evidence in allowlisted workflows" | Implied | Partial | Tests run in `ci.yml`; ten workflow files sit outside the allowlist |
| Diagram | `diagrams/08-qualification-lanes.mmd` node `B1` "EB:B04, EB:B05, EB:B07 + EI22" and node `E1` "G1-G2" | EI22 co-owner; EB:B11 at G1 | Not implemented | No real emulator boot job (EI22) |
| Diagram | `baseline/diagrams/07-engineering.mmd` nodes `V` "Review and CI tests" and `H` "Physical board HIL and workload evidence" | Named lanes | Partial (`V`), not implemented (`H`) | CI tests exist; no HIL evidence |
| Diagram | `diagrams/03`, `04`, `06`, `09`; `baseline/diagrams/01` to `06`, `08` | None | Not applicable | EoSim does not appear in these diagrams |
| Stage | 1, 2 and 4 (ES02 virtual external MCU) | Receives the built image | Not implemented | No ebuild connector (EI22) |
| Stage | 5 Verification (EP5) | Owning repository for simulation, HIL adapters and receipts | Partial | Simulation and HIL code exist; receipts do not |
| Stage | 7 Release (EP6) | Independent tool lane | Not implemented | `release.yml` runs fail on every recorded tag run (v1.0.0 to v3.0.2) (EOSIM-01) |
| Stage | 8 Factory and provisioning | Bench HIL programming path | Partial | `eosim hil flash` exists; EI21 decides the owner |
| Stage | 12 Feedback and change | Claims and architecture set | Partial | This set; EI16 claims gaps |
| Contract | EC06 Test receipt | Producer and authority (with domain owners) | Not implemented | [DATA-FLOW.md](DATA-FLOW.md#provenance-and-evidence-records-produced) |
| Contract | EC02 Target capability record | Producer (target owner) | Not implemented | `eosim doctor` prints text only ([`eosim/cli/main.py`](../../eosim/cli/main.py)) |
| Contract | EC04 Hardware/software interface | Consumer | Not implemented | Hand-written descriptors and register maps ([S03](COMPONENT-DESIGN.md#s03-platform-data-eosimplatforms), [S05](COMPONENT-DESIGN.md#s05-native-engine-eosimenginenative)) |
| Contract | EC05 Build plan / task/result | Consumer required by EI22; the index does not list EoSim | Not implemented | No reader of an ebuild task result in `eosim/` (gap: the index omits EoSim) |
| Contract | EC07 Component release | Producer | Partial | `release.yml` defines checksums and SBOMs ([`.github/workflows/release.yml`](../../.github/workflows/release.yml)); no green run recorded (v1.0.0 to v3.0.2) |
| Contract | EC09 Programming and installation | Not listed; `eosim hil flash` programs bench targets | Not applicable until EI21 decides | EI21 names the programming owner |
| Contract | EC14 Agent and context; EC17 Status/error | Not listed | Not applicable | EoSim's MCP surface has no contract row (EI29); EC17 covers runtime components |

## Organisation ADRs

There is no `decisions/` or `docs/adr/` directory at 03c8820, so no ratification or reference record exists yet. The adoption issue lists the record files to add.

| ADR | Relation (adoption map) | Ratification status in this repository | Repository consequence named by the ADR |
| --- | --- | --- | --- |
| [ADR-208](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-208-typed-evidence-per-target-operation-and-artifact.md) Typed evidence per target, operation and artifact | Ratify (R) | Not started (`decisions/RATIFY-ADR-208.md` absent) | Engine-backend timeout fix; invert the timeout-as-success test; real emulator boot job; check the other success sites |
| [ADR-201](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-201-engineering-planes-separate-from-runtime-layers.md) Engineering planes separate from runtime layers | Reference (ref) | Not started | EoSim is the EP5 simulation owner |
| [ADR-204](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-204-two-entry-journeys-and-three-release-scopes.md) Two entry journeys and three release scopes | Reference (ref) | Not started | Green release path (EOSIM-01) for the independent lane |
| [ADR-205](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-205-separate-draft-evidence-generation-signing-and-field-authority.md) Separate draft, evidence, generation, signing and field authority | Reference (ref) | Not started | Previews labelled unapproved; HIL programming via the single owner |
| [ADR-206](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-206-hardware-silicon-and-low-level-homes.md) Hardware, silicon and low-level homes | Reference (ref) | Not started | Board descriptors carry board IDs |
| [ADR-209](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-209-envirosense-first-reference-product.md) EnviroSense first reference product | Reference (ref) | Not started | EI22 virtual chain |

## Contracts produced and consumed

From the [contract index](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/contracts/contract-index.csv):

| Contract | EoSim role | Current state at 03c8820 |
| --- | --- | --- |
| EC06 Test receipt | Producer (with domain owners); authority (with domain owner) | Not implemented. The closest artifacts are the JSON report written by [`eosim/artifacts/manager.py`](../../eosim/artifacts/manager.py) and the JUnit writer in the same file; neither carries the EC06 fields ([DATA-FLOW.md](DATA-FLOW.md)) |
| EC02 Target capability record | Producer (as a target owner) | Not implemented. `eosim doctor` prints a human-readable report ([`eosim/cli/main.py`](../../eosim/cli/main.py)); no machine-readable capability record exists |
| EC04 Hardware/software interface | Consumer | Not consumed. Platform descriptors are hand-written YAML under [`eosim/platforms/`](../../eosim/platforms/) |
| EC05 Build plan / task/result | Not listed as a consumer; EI22 asks for an ebuild-to-EoSim connector carrying the built image and fixture metadata | No connector exists ([DEPENDENCY-GRAPH.md](DEPENDENCY-GRAPH.md)) |

## Backlog items owned

| Item | Title | Role | GitHub issue |
| --- | --- | --- | --- |
| EB:B11 | EoSim simulation and HIL evidence | Primary | [embeddedos-org/EoSim#190](https://github.com/embeddedos-org/EoSim/issues/190) |
| EI04 | Test evidence semantics before promotion | Primary | [embeddedos-org/EoSim#191](https://github.com/embeddedos-org/EoSim/issues/191) |
| EB:B12 | Native EoS and vendor-board reference | Co-owner | [embeddedos-org/eos#616](https://github.com/embeddedos-org/eos/issues/616) |
| EB:B16 | Enterprise runner and robotics | Co-owner | [embeddedos-org/ebuild#566](https://github.com/embeddedos-org/ebuild/issues/566) |
| EI08 | Reference EnviroSense profile and coherent deployment | Co-owner | [embeddedos-org/embeddedos-stack#68](https://github.com/embeddedos-org/embeddedos-stack/issues/68) |
| EI16 | Claims and evidence cleanup | Co-owner | [embeddedos-org/.github#57](https://github.com/embeddedos-org/.github/issues/57) |
| EI17 | Architecture doc set wave 1 | Co-owner | [embeddedos-org/ebuild#571](https://github.com/embeddedos-org/ebuild/issues/571) |
| EI21 | Component boundary migrations | Co-owner | [embeddedos-org/eOffice#140](https://github.com/embeddedos-org/eOffice/issues/140) |
| EI22 | Virtual MCU chain | Co-owner | [embeddedos-org/ebuild#572](https://github.com/embeddedos-org/ebuild/issues/572) |
| EI34 | Board-ID derivation for board descriptors | Co-owner | [embeddedos-org/ePhysicalAI-PCB-Hardware-Designs#152](https://github.com/embeddedos-org/ePhysicalAI-PCB-Hardware-Designs/issues/152) |

Key adoption actions from the adoption map: unexpected timeout returns non-pass in both engine backends and the inverted test is fixed (M04, EI04); real QEMU or Renode boot job (EI22); record MCP, REST and HIL surfaces (this set, [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#public-interfaces)); green release (EOSIM-01); correct the compliance claim (EOSIM-04, EI16).

## Repository-local ADRs and design documents

No `decisions/`, `docs/adr/` or `adr/` directory exists at 03c8820, and no file in the repository uses ADR numbering (search for `ADR-` outside `docs/architecture/`). EI17 asks wave 1 repositories for an ADR directory (`decisions/`) holding the ratification records.

The repository does hold design notes and one recorded decision. Each is reconciled with this set and with the organisation design (rule 9):

| Document | What it decides or describes | Status against this set | Notes |
| --- | --- | --- | --- |
| [`docs/architecture.md`](../architecture.md) | Single-file layer diagram, module tree, engine cascade, check types | Superseded by this set; conflicts with the code | Counts "52+ hardware targets", "7 engine classes" and "19 domain simulators" against 161 descriptors, 10 engine classes and 52 simulator modules; names `artifacts/collector.py` (the file is [`manager.py`](../../eosim/artifacts/manager.py)); lists 8 check types where [`runner.py`](../../eosim/tests/runner.py) has 4 and [`scenarios.py`](../../eosim/tests/scenarios.py) has 4 more. Tracked in [EoSim#193](https://github.com/embeddedos-org/EoSim/issues/193) |
| [`docs/engine-integration.md`](../engine-integration.md) | Lists 10 engine backends and the steps to add one | Agrees | Matches [S04](COMPONENT-DESIGN.md#s04-engine-backends-eosimenginebackendpy) |
| [`docs/mcp-conformance-2026-07-28.md`](../mcp-conformance-2026-07-28.md) | Probe of the MCP server against protocol revision 2026-07-28; gaps G1 to G4 | Agrees (historical) | Records G1 to G4 as closed; [`eosim/mcp/server.py`](../../eosim/mcp/server.py) implements `server/discover`, the `_meta` checks and the `initialize` rejection |
| [`docs/mcp-gateway-eval.md`](../mcp-gateway-eval.md) | "Decision recorded" 2026-10-05: one MCP gateway (Klavis Strata) in front of the organisation's MCP servers, including hardware bridges and a CAD surface | Conflict | A cross-repository agent-fabric decision recorded in one component repository; no organisation ADR or design section places an MCP gateway, while ADR-207 decision 2 and EI14 govern agent tools and ADR-203 keeps cross-repository interfaces in one index. Gap below |
| [`docs/bci-harness-spec.md`](../bci-harness-spec.md) | BCI harness (BIO1): synthetic EEG stream, fault and stale-data injection; states "Contract change: no" and feeds the eAI `bci/` decoder | Conflict | ADR-207 decision 4 and EI20 move BCI from eAI to eNI, and EI29 lists eNI biosignal frames among interfaces that need a contract row. Agrees with this set on placement ([S06](COMPONENT-DESIGN.md#s06-domain-simulators-eosimenginenativesimulators)). Gap below |
| [`docs/thread-border-router.md`](../thread-border-router.md) | Thread border-router and Matter commissioning simulation (H4); "port vs simulate" decision; explicit non-claims | Agrees | Simulation-only scope matches ADR-208 rule 1 (simulation is a separate evidence dimension) |
| [`docs/production-deployment.md`](../production-deployment.md), [`enterprise/docs/deployment-guide.md`](../../enterprise/docs/deployment-guide.md) | Running the REST API as a service (Docker, Compose, Kubernetes) | Not placed | No design placement for a hosted EoSim service ([S26](COMPONENT-DESIGN.md#s26-enterprise-deployment-templates-enterprise)); gap below |
| [`docs/TEST_REPORT.md`](../TEST_REPORT.md) | v3.0.1 test report with a "Production Readiness Checklist" | Conflict (claims) | Audited maturity is Alpha; production wording without evidence is EI16 scope |
| [`.ai/architect.md`](../../.ai/architect.md), [`VERIFY.md`](../../VERIFY.md), [`ORCHESTRATION.md`](../../ORCHESTRATION.md), [`MODES.md`](../../MODES.md), [`QUALITY.md`](../../QUALITY.md), [`TESTING.md`](../../TESTING.md) | Generated agent working rules (`eos-ai-scaffold`) | Agrees | No architecture statements; `VERIFY.md` states (`PASS`, `FAIL`, `NOT RUN`, `UNKNOWN`) are compatible with, but fewer than, the ADR-208 result classes |

## How to keep the set current

- Update the "Last verified against" line in every file when a statement is re-checked against a newer commit, and re-check every cited path.
- When a backlog item listed above closes, move its statement from "Target state" to "Current state" in the affected file and cite the evidence (workflow job or file).
- Any new public surface (CLI command, MCP tool, REST route, HIL command) is added to [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#public-interfaces) in the same pull request.
- Lint with `npx -y markdownlint-cli2 "docs/architecture/*.md"` using the organisation `.markdownlint.json`.

## Organisation design

- Package: <https://github.com/embeddedos-org/.github/tree/master/docs/ecosystem>
- End-to-end flow: <https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/end-to-end-flow.md>
- Adoption issue: [embeddedos-org/EoSim#192](https://github.com/embeddedos-org/EoSim/issues/192)
- Backlog issues: [EoSim#190](https://github.com/embeddedos-org/EoSim/issues/190) (EB:B11), [EoSim#191](https://github.com/embeddedos-org/EoSim/issues/191) (EI04), [eos#616](https://github.com/embeddedos-org/eos/issues/616) (EB:B12), [ebuild#566](https://github.com/embeddedos-org/ebuild/issues/566) (EB:B16), [embeddedos-stack#68](https://github.com/embeddedos-org/embeddedos-stack/issues/68) (EI08), [.github#57](https://github.com/embeddedos-org/.github/issues/57) (EI16), [ebuild#571](https://github.com/embeddedos-org/ebuild/issues/571) (EI17), [eOffice#140](https://github.com/embeddedos-org/eOffice/issues/140) (EI21), [ebuild#572](https://github.com/embeddedos-org/ebuild/issues/572) (EI22), [ePhysicalAI-PCB-Hardware-Designs#152](https://github.com/embeddedos-org/ePhysicalAI-PCB-Hardware-Designs/issues/152) (EI34)

## Gap tracking

The gaps in this set that no existing backlog item covered are tracked in [EoSim#193](https://github.com/embeddedos-org/EoSim/issues/193) (one checklist; P1 gaps have their own linked issues). Organisation-level gaps found in the same pass became backlog items EI27 to EI35 in the [ecosystem backlog](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/backlog/ecosystem-backlog.yaml). Gaps found in the second pass (2026-12-16, design-flow traceability) are in the "Second pass" section of [EoSim#193](https://github.com/embeddedos-org/EoSim/issues/193); those whose fix belongs in the organisation design are tracked there by EI36 to EI40 in the [ecosystem backlog](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/backlog/ecosystem-backlog.yaml) or by open decisions OD-13 to OD-16 ([open decisions](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/open-decisions.md)).

## Gaps

| Gap | Evidence | Design reference | Tracked by |
| --- | --- | --- | --- |
| No ADR directory and no ratification or reference records for ADR-208 (R), ADR-201, ADR-204, ADR-205, ADR-206 and ADR-209 | No `decisions/` or `docs/adr/` directory at 03c8820 | EI17; adoption map row | [EoSim#192](https://github.com/embeddedos-org/EoSim/issues/192) |
| Priority inversion: EI08 (P0) depends on EB:B11 (P1), EoSim's primary HIL evidence item; the design leaves the choice open | Backlog items EI08 and EB:B11; open decision OD-10 | OD-10 | OD-10 (open decision, no backlog item) |
| The capability register names EoSim as co-owner of E07, L05, L06, I13, HW30, AO08, V1027 and V1038 (and through them S2-06, S2-24, S2-25, S2-63), but no backlog item allocates or defers any of them; EB:B11 and EI22 cover F07, F08, L01 and L11 in substance only. The repository implements them as models or not at all | [Design-flow traceability](#design-flow-traceability) register rows; backlog has no reference to these register IDs; [`eosim/analysis/`](../../eosim/analysis/), [`eosim/digital_twin/twin.py`](../../eosim/digital_twin/twin.py) | Capability register; EI31 sets the precedent of allocating or deferring register entries (H11, V1029) | tracked in [EoSim#193](https://github.com/embeddedos-org/EoSim/issues/193) |
| Test-orchestration ownership disagrees inside the design: register F07 names "EoSim + .github + component tests", end-to-end flow stage 5 names "ebuild (test orchestration)", and the hardware reference names "EoSim/HIL and ebuild" as hardware test runner | Capability register F07; `end-to-end-flow.md` stage 5 "Owning repos"; `hardware-engineering-reference.md` logical-function table | Register F07, L11; end-to-end flow stage 5 | tracked in [EoSim#193](https://github.com/embeddedos-org/EoSim/issues/193) |
| The flow matrix has no row for EoSim's engineering-plane crossings: a Z3 agent calling Z5 engineering tools (the MCP server), Z5 bench programming and debugging of a physical target (`eosim hil`), and the hand-over of simulation receipts to ebuild. Flow F24 covers only CI to signer, and ADR-207 decision 2 forbids an engineering debugger route to a HAL without saying what the bench path requires | [`eosim/mcp/`](../../eosim/mcp/), [`eosim/integrations/hil_session.py`](../../eosim/integrations/hil_session.py); flow matrix rows F01 to F34 | Flow matrix; ADR-207 decision 2; EI21; EI14 | tracked in [EoSim#193](https://github.com/embeddedos-org/EoSim/issues/193) |
| The contract index lists ebuild executors, EoStudio and CI lanes as EC05 consumers but not EoSim, although EI22 requires an ebuild-to-EoSim connector carrying the built image and fixture metadata | Contract index row EC05; backlog EI22 criterion 2 | EC05, EI22, ADR-203 | tracked in [EoSim#193](https://github.com/embeddedos-org/EoSim/issues/193) |
| Environment configuration, enterprise templates and client shells describe a hosted EoSim service with web, mobile and browser front ends; the design places EoSim only in the engineering plane (EP5, Z5) and EI30 does not list these parts | [`eosim/config/production.py`](../../eosim/config/production.py), [`enterprise/`](../../enterprise/), [`extension/`](../../extension/), [`mobile/`](../../mobile/), [`android/`](../../android/), [`ios/`](../../ios/) | ADR-201, ADR-207 (zone placement), EI30 | tracked in [EoSim#193](https://github.com/embeddedos-org/EoSim/issues/193) (claims part: EI16) |
| [`docs/mcp-gateway-eval.md`](../mcp-gateway-eval.md) records an organisation-wide decision (one MCP gateway in front of the organisation's MCP servers, including hardware bridges) inside EoSim, with no organisation ADR | [`docs/mcp-gateway-eval.md`](../mcp-gateway-eval.md) "Decision" | ADR-203, ADR-207 decision 2, EI14 | tracked in [EoSim#193](https://github.com/embeddedos-org/EoSim/issues/193) |
| [`docs/bci-harness-spec.md`](../bci-harness-spec.md) names the eAI `bci/` decoder as the consumer of the harness stream and records no contract change, while ADR-207 decision 4 and EI20 move BCI to eNI | [`docs/bci-harness-spec.md`](../bci-harness-spec.md) Overview and section 6 | ADR-207 decision 4, EI20, EI29 | tracked in [EoSim#193](https://github.com/embeddedos-org/EoSim/issues/193) |
