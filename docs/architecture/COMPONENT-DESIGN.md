# EoSim: Component design

- Status: Proposed
- Last verified against: master at 03c8820
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Component table

Ownership: [`CODEOWNERS`](../../CODEOWNERS) assigns every path (`*`) to the repository maintainers; no per-component owner is recorded. The "Owner" column therefore says "maintainers (CODEOWNERS `*`)" for every row and is listed once here instead of repeated.

| Component | Path | Responsibility (what the code does at 03c8820) |
| --- | --- | --- |
| CLI | [`eosim/cli/main.py`](../../eosim/cli/main.py) | Click command tree: registry queries, `run`, `test`, `validate`, `artifact`, `doctor`, `simulator`, `domain`, `modeling`, `eos`, `ecosystem`, `gui`, `hil`, `bridge`, `api` |
| Platform model and registry | [`eosim/core/platform.py`](../../eosim/core/platform.py), [`eosim/core/registry.py`](../../eosim/core/registry.py), [`eosim/core/schema.py`](../../eosim/core/schema.py) | `Platform` dataclass loaded from `platform.yml`; filter, search, group and statistics; validation constants (architectures, engines, classes, domains) |
| Platform data | [`eosim/platforms/`](../../eosim/platforms/) | 161 platform directories with `platform.yml`, optional `tests.yml`, Renode `.resc`/`.repl`; templates in [`eosim/platforms/templates/`](../../eosim/platforms/templates/) |
| Engine backends | [`eosim/engine/backend.py`](../../eosim/engine/backend.py) | `SimResult` record; `RenodeEngine`, `QemuEngine`, `EoSimEngine`, `QemuLiveEngine` and bridge engines (X-Plane, Gazebo, OpenFOAM, CARLA, AirSim, ROS 2); `get_engine()` selection |
| Native engine | [`eosim/engine/native/`](../../eosim/engine/native/) | `VirtualMachine` with CPU, memory, bus and peripheral models; returns a `reason` (`halted`, `timeout`, `cycle-limit`, `undefined-instruction`, `no-firmware`) |
| Domain simulators | [`eosim/engine/native/simulators/`](../../eosim/engine/native/simulators/) | 52 simulator modules registered in `SIMULATOR_MAP` and created by `SimulatorFactory` |
| QEMU protocol clients | [`eosim/engine/qemu/`](../../eosim/engine/qemu/) | QMP client, GDB remote client, ELF loader, state bridge |
| Test checks and scenarios | [`eosim/tests/runner.py`](../../eosim/tests/runner.py), [`eosim/tests/scenarios.py`](../../eosim/tests/scenarios.py) | Evaluate `tests.yml` checks (`serial_contains`, `exit_code`, `timeout`, `boot_success`) against a `SimResult`; YAML scenarios |
| Artifacts | [`eosim/artifacts/manager.py`](../../eosim/artifacts/manager.py) | `collect_artifacts()` writes a JSON report and copies the log; `generate_junit()` writes JUnit XML |
| MCP server | [`eosim/mcp/server.py`](../../eosim/mcp/server.py), [`eosim/mcp/tools.py`](../../eosim/mcp/tools.py) | Newline-delimited JSON-RPC 2.0 over stdio; 8 tools |
| REST and WebSocket API | [`eosim/api/server.py`](../../eosim/api/server.py), [`eosim/api/routes.py`](../../eosim/api/routes.py), [`eosim/api/websocket.py`](../../eosim/api/websocket.py) | FastAPI application with health, registry and in-memory simulation routes; a WebSocket handler class |
| HIL | [`eosim/integrations/openocd.py`](../../eosim/integrations/openocd.py), [`eosim/integrations/serial_bridge.py`](../../eosim/integrations/serial_bridge.py), [`eosim/integrations/hil_session.py`](../../eosim/integrations/hil_session.py) | OpenOCD process management, flash, halt, resume, reset; serial port bridge; session object combining GDB, OpenOCD and serial |
| External bridges | [`eosim/integrations/`](../../eosim/integrations/) (`xplane.py`, `gazebo.py`, `openfoam.py`, `carla.py`, `airsim.py`, `ros2.py`, `rover_ros2.py`, `ns3.py`, `matlab.py`, `verilator.py`, `docker_sim.py`) | Client adapters to external simulators; each needs the external tool installed |
| EoS and ecosystem runner | [`eosim/integrations/eos_runner.py`](../../eosim/integrations/eos_runner.py), [`eosim/integrations/ecosystem.py`](../../eosim/integrations/ecosystem.py) | CMake configure, build and test of an EoS tree; discovery and build/test of every Git repository in a workspace with statuses PASS, FAIL, SKIP, ERROR, DEPS |
| Host detection | [`eosim/core/host.py`](../../eosim/core/host.py) | Host OS facts; Renode and QEMU binary resolution |
| Jobs and clusters | [`eosim/core/jobs.py`](../../eosim/core/jobs.py), [`eosim/core/cluster.py`](../../eosim/core/cluster.py) | File-backed job records; cluster YAML loading and validation (no CLI command runs clusters, per [`README.md`](../../README.md)) |
| Domain and modelling catalogs | [`eosim/core/domains.py`](../../eosim/core/domains.py), [`eosim/core/modeling.py`](../../eosim/core/modeling.py) | Static catalogs printed by `eosim domain` and `eosim modeling` |
| Analysis | [`eosim/analysis/`](../../eosim/analysis/) | Power, thermal, timing, safety and security helper models |
| GUI | [`eosim/gui/`](../../eosim/gui/) | Tkinter application, panels and 32 domain renderers |
| Other libraries | [`eosim/digital_twin/`](../../eosim/digital_twin/), [`eosim/codegen/`](../../eosim/codegen/), [`eosim/network/`](../../eosim/network/), [`eosim/i18n/`](../../eosim/i18n/), [`eosim/plugins/`](../../eosim/plugins/), [`eosim/config/`](../../eosim/config/) | Digital twin mirror, code generation, network topology model, translations (10 locale files), plugin base and loader, environment configuration |

## Public interfaces

The adoption map asks this set to record the MCP, REST and HIL surfaces (EB:B11 acceptance criterion 4).

### CLI

Entry point `eosim` ([`pyproject.toml`](../../pyproject.toml) `[project.scripts]`); also `python -m eosim` ([`eosim/__main__.py`](../../eosim/__main__.py)). Reference: [`docs/cli-reference.md`](../cli-reference.md).

| Command | Options that change evidence | Implementation |
| --- | --- | --- |
| `eosim run <platform>` | `--firmware`, `--timeout` (default 60), `--dry-run` (QEMU only; refused on other engines), `--expect TEXT` (QEMU), `--log-dir` (default `out/logs`) | `run`, `_run_qemu`, `_run_renode`, `_run_eosim` in [`eosim/cli/main.py`](../../eosim/cli/main.py) |
| `eosim test <platform>` | `--timeout`; `--junit/--no-junit` is accepted | `test` → `get_engine(plat).run()` → `run_checks()` |
| `eosim validate [config] [--all]` | — | `validate` → [`eosim/core/schema.py`](../../eosim/core/schema.py) |
| `eosim artifact <platform>` | `--output` | `artifact` (writes a manifest file) |
| `eosim doctor` | — | `doctor` → [`eosim/core/host.py`](../../eosim/core/host.py) |
| `eosim hil detect\|connect\|flash\|monitor` | `--adapter` (default `stlink`), `--target` (default `stm32f4`), `--serial`, `--gdb-port` | `hil_*` → [`eosim/integrations/openocd.py`](../../eosim/integrations/openocd.py) |
| `eosim eos find\|build\|test\|test-suite`, `eosim ecosystem` | `--source`, `--workspace`, `--only`, `--simulate/--no-simulate` | [`eosim/integrations/eos_runner.py`](../../eosim/integrations/eos_runner.py), [`eosim/integrations/ecosystem.py`](../../eosim/integrations/ecosystem.py) |
| `eosim list\|search\|info\|stats`, `domain`, `modeling`, `simulator`, `bridge`, `gui`, `api` | — | [`eosim/cli/main.py`](../../eosim/cli/main.py) |

### MCP server (stdio)

Started with `python -m eosim.mcp` ([`eosim/mcp/__main__.py`](../../eosim/mcp/__main__.py)); described for the MCP Registry by [`server.json`](../../server.json). Protocol revision `2026-07-28`, server name `eosim-mcp`, server version `0.1.0` ([`eosim/mcp/server.py`](../../eosim/mcp/server.py)). Methods: `server/discover`, `tools/list`, `tools/call`, `ping`; `initialize` is rejected with -32601. Conformance notes: [`docs/mcp-conformance-2026-07-28.md`](../mcp-conformance-2026-07-28.md).

| Tool | Behaviour (from the `TOOLS` table and tool functions in [`eosim/mcp/tools.py`](../../eosim/mcp/tools.py)) |
| --- | --- |
| `list_platforms` | Registry listing with filters |
| `sim_launch` | Dry-run by default (returns the launch plan); with `dry_run: false` spawns `python -m eosim run` detached and writes a session record |
| `sim_build` | Dry-run by default; otherwise builds an EoS tree and returns a bounded log tail |
| `sim_flash` | Dry-run by default; otherwise copies the image to `out/firmware/<platform>/` with a `.meta.json` sidecar (sha256, size, staged_at) |
| `sim_status` | Session state from the session record and process liveness |
| `console_tail` | Tail of a session log |
| `gpio_poke` | Dry-run by default; appends a GPIO event to the session's `.gpio.jsonl` control file |
| `net_capture` | Offline summary of a recorded pcap (no payloads) |

### REST and WebSocket API

Started with `eosim api` or `uvicorn eosim.api.server:app` ([`eosim/api/server.py`](../../eosim/api/server.py)); needs the `api` extra. Guide: [`docs/rest-api-guide.md`](../rest-api-guide.md).

| Method and path | Purpose ([`eosim/api/routes.py`](../../eosim/api/routes.py)) |
| --- | --- |
| `GET /health`, `GET /api/v1/health`, `GET /api/v1/version` | Health and version |
| `GET /api/v1/platforms`, `/api/v1/domains`, `/api/v1/simulators`, `/api/v1/templates`, `/api/v1/metrics` | Registry and catalog reads |
| `GET /api/v1/simulations`, `GET /api/v1/simulations/{name}/state` | List in-memory simulations; read state |
| `POST /api/v1/simulations/{name}/tick`, `POST /api/v1/simulations/{name}/reset` | Advance or reset an in-memory simulation |
| `WS /ws/simulations/{name}` | Documented in [`docs/rest-api-guide.md`](../rest-api-guide.md); handler class `SimulationWebSocket` in [`eosim/api/websocket.py`](../../eosim/api/websocket.py). No code under `eosim/` imports it or registers it with the application (search for `SimulationWebSocket` at 03c8820) |

The in-memory simulation set is filled by `EoSimAPIServer.add_simulation()`; at 03c8820 the only callers are unit tests ([`tests/unit/test_api_routes.py`](../../tests/unit/test_api_routes.py), [`tests/unit/test_full_coverage.py`](../../tests/unit/test_full_coverage.py)). No route creates a simulation.

### HIL

`eosim hil` commands and the `HILSession` class drive real targets through OpenOCD and a serial port. Guide: [`docs/hil-guide.md`](../hil-guide.md). `eosim hil flash` is one of the three programming paths named by EI21 (with eBoot `tools/eflash.py` and `ebuild flash`).

### Python library

Importable entry points used across components: `Platform`, `discover_platforms`, `PlatformRegistry`, `validate_platform` ([`eosim/core/__init__.py`](../../eosim/core/__init__.py)); `get_engine`, `SimResult` ([`eosim/engine/backend.py`](../../eosim/engine/backend.py)); `run_checks` ([`eosim/tests/runner.py`](../../eosim/tests/runner.py)); `VirtualMachine` ([`eosim/engine/native/__init__.py`](../../eosim/engine/native/__init__.py)). The package ships `py.typed` ([`eosim/py.typed`](../../eosim/py.typed)).

## Component diagram

```mermaid
flowchart TB
  cli["CLI (eosim/cli/main.py)"]
  mcp["MCP server (eosim/mcp)"]
  api["REST API (eosim/api)"]
  reg["Registry (eosim/core)"]
  data["Platform data (eosim/platforms)"]
  backend["Engine backends (engine/backend.py)"]
  native["Native VM (engine/native)"]
  sims["Domain simulators (engine/native/simulators)"]
  qclients["QEMU clients (engine/qemu)"]
  checks["Checks (eosim/tests/runner.py)"]
  art["Artifacts (eosim/artifacts)"]
  hil["HIL (integrations/openocd, serial_bridge, hil_session)"]
  eco["EoS + ecosystem runner (integrations)"]
  mcp -- "subprocess: python -m eosim run" --> cli
  cli --> reg --> data
  cli --> backend
  cli -- "eosim run (direct launchers)" --> native
  backend --> native
  backend --> qclients
  native --> sims
  cli --> checks --> backend
  cli --> hil
  cli --> eco
  api --> reg
  api --> sims
  art --> backend
```

`eosim run` uses launchers in the CLI module (`_run_qemu`, `_run_renode`, `_run_eosim`), while `eosim test` uses the engine classes through `get_engine()`. The two paths implement timeout handling separately; see [ERROR-HANDLING.md](ERROR-HANDLING.md).

## Extension points

| Extension point | Mechanism | Evidence |
| --- | --- | --- |
| New platform | Add a directory with `platform.yml` (and optional `tests.yml`) under `eosim/platforms/`; validated by `eosim validate` and the `validate-platforms` CI job | [`docs/platform-authoring.md`](../platform-authoring.md), [`eosim/platforms/templates/`](../../eosim/platforms/templates/), [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) |
| New domain simulator | Subclass `BaseSimulator` and register in `SIMULATOR_MAP` | [`eosim/engine/native/simulators/__init__.py`](../../eosim/engine/native/simulators/__init__.py) |
| New engine | Add an engine class with `available()` and `run()` returning `SimResult`, and a branch in `get_engine()` | [`eosim/engine/backend.py`](../../eosim/engine/backend.py), [`docs/engine-integration.md`](../engine-integration.md) |
| Plugins | Subclass `PluginBase`; `PluginLoader` imports `.py` files from configured directories. No CLI command or server constructs a `PluginLoader` at 03c8820 | [`eosim/plugins/base.py`](../../eosim/plugins/base.py), [`eosim/plugins/loader.py`](../../eosim/plugins/loader.py), [`docs/plugin-development.md`](../plugin-development.md) |
| MCP tool | Add an entry to `TOOLS` with an `inputSchema` | [`eosim/mcp/tools.py`](../../eosim/mcp/tools.py) |
| Translations | Add a locale JSON file | [`eosim/i18n/locales/`](../../eosim/i18n/locales/) |
| Agent skills | Skill documents for MCP use and flash debugging | [`skills/eosim-mcp/SKILL.md`](../../skills/eosim-mcp/SKILL.md), [`skills/eosim-flash-debug/SKILL.md`](../../skills/eosim-flash-debug/SKILL.md) |

## Current state

- The surfaces the design names (MCP server with 8 tools, REST API, `hil flash`) exist at the paths above. The WebSocket endpoint is defined but not registered, and the REST simulation routes have no creation path (see [Public interfaces](#public-interfaces)).
- Two run paths exist: CLI launchers (`eosim run`) and engine classes (`eosim test`, `collect_artifacts`). Their result semantics differ (see [ERROR-HANDLING.md](ERROR-HANDLING.md)).
- `eosim test` accepts `--junit/--no-junit`, but the function body does not use the flag ([`eosim/cli/main.py`](../../eosim/cli/main.py), `test`); the README says the command "can write JUnit XML" ([`README.md`](../../README.md)). Not verified.
- Fault injection: a search for fault-injection code finds it in the BCI simulator ([`eosim/engine/native/simulators/bci.py`](../../eosim/engine/native/simulators/bci.py)) and as a catalog entry in [`eosim/core/modeling.py`](../../eosim/core/modeling.py); no general fault-injection component exists.
- The analysis modules carry standard names in their docstrings: [`eosim/analysis/safety.py`](../../eosim/analysis/safety.py) ("ISO 26262, IEC 61508") and [`eosim/analysis/security.py`](../../eosim/analysis/security.py) ("ISO 21434, IEC 62443"); [`docs/analysis-guide.md`](../analysis-guide.md) has a "Functional Safety (ISO 26262 / IEC 61508)" section. This is the claim EOSIM-04 names.

## Target state (v10.2.1)

- Components align with the target responsibility in `architecture.md` §2 and the logical map in §14: backend capabilities, fixtures, run receipts, fault and HIL.
- A receipt component produces EC06 receipts from every run path, with the fields ADR-208 rule 2 lists (EB:B11, EI04).
- A capability component reports EC02 target capability records per platform and engine (EB:B11 "capability negotiation").
- Fault injection is available beyond one simulator and recorded in receipts (EB:B11, end-to-end flow stage 5).
- One device-programming owner is chosen among eBoot `eflash.py`, `ebuild flash` and `eosim hil flash`; the others become thin wrappers (EI21, ADR-205 consequence "HIL programming via the single owner").
- Analysis modules make no compliance or certification claim without scope and an independent process; otherwise "not assessed" (ADR-208 rule 6, EI16, EOSIM-04).
- MCP tools, as agent tools in zone Z3, meet the Z3 admission criteria (EI14, `architecture.md` §5.3) before a profile includes them.

## Gaps

| Gap | Evidence | Design reference | Tracked by |
| --- | --- | --- | --- |
| Analysis modules and guide label list trackers with ISO 26262, IEC 61508, ISO 21434 and IEC 62443 | [`eosim/analysis/safety.py`](../../eosim/analysis/safety.py), [`eosim/analysis/security.py`](../../eosim/analysis/security.py), [`docs/analysis-guide.md`](../analysis-guide.md) | EOSIM-04, ADR-208 rule 6 | EI16 ([.github#57](https://github.com/embeddedos-org/.github/issues/57)) |
| The design says EoSim ships a REST/WebSocket API, but the WebSocket handler is not registered and no route or caller outside tests creates a simulation | [`eosim/api/websocket.py`](../../eosim/api/websocket.py), [`eosim/api/server.py`](../../eosim/api/server.py) (`add_simulation`), [`eosim/api/routes.py`](../../eosim/api/routes.py), [`docs/rest-api-guide.md`](../rest-api-guide.md) | `architecture.md` §2 EoSim row; EB:B11 criterion 4 | [EoSim#193](https://github.com/embeddedos-org/EoSim/issues/193) |
| No organisation contract covers EoSim's MCP tool surface, REST API or HIL commands; consumers have no versioned interface record in the contract index | [`eosim/mcp/tools.py`](../../eosim/mcp/tools.py), [`eosim/api/routes.py`](../../eosim/api/routes.py); contract index has no such row | ADR-203 (one contract index); EB:B11 criterion 4 | [EoSim#193](https://github.com/embeddedos-org/EoSim/issues/193) |
| `eosim test --junit` is accepted and documented but writes no JUnit XML | [`eosim/cli/main.py`](../../eosim/cli/main.py) (`test`), [`README.md`](../../README.md) | ADR-208 rule 6 (claims follow evidence) | [EoSim#193](https://github.com/embeddedos-org/EoSim/issues/193) |
| Fault injection exists only in the BCI simulator | [`eosim/engine/native/simulators/bci.py`](../../eosim/engine/native/simulators/bci.py) | EB:B11; end-to-end flow stage 5 | EB:B11 ([EoSim#190](https://github.com/embeddedos-org/EoSim/issues/190)) |
| No single device-programming owner; `eosim hil flash` is one of three paths | [`eosim/cli/main.py`](../../eosim/cli/main.py) (`hil_flash`), [`eosim/integrations/openocd.py`](../../eosim/integrations/openocd.py) | EI21, ADR-205 | EI21 ([eOffice#140](https://github.com/embeddedos-org/eOffice/issues/140)) |
