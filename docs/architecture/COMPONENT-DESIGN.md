# EoSim: Component design

- Status: Proposed
- Last verified against: master at 03c8820
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Component table

Ownership: [`CODEOWNERS`](../../CODEOWNERS) assigns every path (`*`) to the repository maintainers; no per-component owner is recorded. The "Owner" column therefore says "maintainers (CODEOWNERS `*`)" for every row and is listed once here instead of repeated. The "Subsystem" column links to the subsection that describes each part in depth (rule 9 of the organisation template).

| Component | Path | Responsibility (what the code does at 03c8820) | Subsystem |
| --- | --- | --- | --- |
| CLI | [`eosim/cli/main.py`](../../eosim/cli/main.py) | Click command tree: registry queries, `run`, `simulate`, `test`, `validate`, `artifact`, `doctor`, `simulator`, `domain`, `modeling`, `eos`, `ecosystem`, `gui`, `hil`, `bridge`, `api` | [S01](#s01-cli-eosimcli) |
| Platform model and registry | [`eosim/core/platform.py`](../../eosim/core/platform.py), [`eosim/core/registry.py`](../../eosim/core/registry.py), [`eosim/core/schema.py`](../../eosim/core/schema.py) | `Platform` dataclass loaded from `platform.yml`; filter, search, group and statistics; validation constants (architectures, engines, classes, domains, modelling methods) | [S02](#s02-core-model-eosimcore) |
| Platform data | [`eosim/platforms/`](../../eosim/platforms/) | 161 platform directories with `platform.yml`, 46 with `tests.yml`, four extra variant files; two templates in [`eosim/platforms/templates/`](../../eosim/platforms/templates/). No engine script (`.resc`, `.repl`) or boot image is tracked in Git | [S03](#s03-platform-data-eosimplatforms) |
| Engine backends | [`eosim/engine/backend.py`](../../eosim/engine/backend.py), [`eosim/engine/peripherals.py`](../../eosim/engine/peripherals.py) | `SimResult` record; `RenodeEngine`, `QemuEngine`, `EoSimEngine`, `QemuLiveEngine` and bridge engines (X-Plane, Gazebo, OpenFOAM, CARLA, AirSim, ROS 2); `get_engine()` selection; Renode peripheral snippets | [S04](#s04-engine-backends-eosimenginebackendpy) |
| Native engine | [`eosim/engine/native/`](../../eosim/engine/native/) | `VirtualMachine` with CPU, memory bus and peripheral models; returns a `reason` (`halted`, `timeout`, `cycle-limit`, `undefined-instruction`, `no-firmware`) | [S05](#s05-native-engine-eosimenginenative) |
| Domain simulators | [`eosim/engine/native/simulators/`](../../eosim/engine/native/simulators/) | 52 simulator modules; 171 product-type keys in `SIMULATOR_MAP`, created by `SimulatorFactory` | [S06](#s06-domain-simulators-eosimenginenativesimulators) |
| QEMU protocol clients | [`eosim/engine/qemu/`](../../eosim/engine/qemu/) | QMP client, GDB remote client, ELF loader, state bridge | [S07](#s07-qemu-protocol-clients-eosimengineqemu) |
| Test checks and scenarios | [`eosim/tests/runner.py`](../../eosim/tests/runner.py), [`eosim/tests/scenarios.py`](../../eosim/tests/scenarios.py) | Evaluate `tests.yml` checks against a `SimResult`; evaluate YAML scenario steps against captured output | [S08](#s08-runtime-checks-and-scenarios-eosimtests) |
| Artifacts | [`eosim/artifacts/manager.py`](../../eosim/artifacts/manager.py) | `collect_artifacts()` writes a JSON report and copies the log; `generate_junit()` writes JUnit XML | [S09](#s09-artifacts-eosimartifacts) |
| MCP server | [`eosim/mcp/server.py`](../../eosim/mcp/server.py), [`eosim/mcp/tools.py`](../../eosim/mcp/tools.py) | Newline-delimited JSON-RPC 2.0 over stdio; 8 tools | [S10](#s10-mcp-server-eosimmcp) |
| REST and WebSocket API | [`eosim/api/server.py`](../../eosim/api/server.py), [`eosim/api/routes.py`](../../eosim/api/routes.py), [`eosim/api/websocket.py`](../../eosim/api/websocket.py) | FastAPI application with health, registry and in-memory simulation routes; a WebSocket handler class | [S11](#s11-rest-and-websocket-api-eosimapi) |
| HIL | [`eosim/integrations/openocd.py`](../../eosim/integrations/openocd.py), [`eosim/integrations/serial_bridge.py`](../../eosim/integrations/serial_bridge.py), [`eosim/integrations/hil_session.py`](../../eosim/integrations/hil_session.py) | OpenOCD process management, flash, halt, resume, reset; serial port bridge; session object combining GDB, OpenOCD and serial | [S12](#s12-hil-adapters-eosimintegrations) |
| External bridges | [`eosim/integrations/`](../../eosim/integrations/) (`xplane.py`, `gazebo.py`, `openfoam.py`, `carla.py`, `airsim.py`, `ros2.py`, `rover_ros2.py`, `ns3.py`, `matlab.py`, `verilator.py`, `docker_sim.py`) | Client adapters to external simulators; each needs the external tool installed | [S13](#s13-external-simulator-bridges-eosimintegrations) |
| EoS and ecosystem runner | [`eosim/integrations/eos_runner.py`](../../eosim/integrations/eos_runner.py), [`eosim/integrations/ecosystem.py`](../../eosim/integrations/ecosystem.py) | CMake configure, build and test of an EoS tree; discovery and build/test of every Git repository in a workspace with statuses PASS, FAIL, SKIP, ERROR, DEPS | [S14](#s14-eos-and-ecosystem-runners-eosimintegrations) |
| Host detection, jobs, clusters, catalogs | [`eosim/core/host.py`](../../eosim/core/host.py), [`eosim/core/jobs.py`](../../eosim/core/jobs.py), [`eosim/core/cluster.py`](../../eosim/core/cluster.py), [`eosim/core/domains.py`](../../eosim/core/domains.py), [`eosim/core/modeling.py`](../../eosim/core/modeling.py) | Host OS facts and engine binary resolution; file-backed job records; cluster YAML; static domain and modelling catalogs | [S02](#s02-core-model-eosimcore) |
| Analysis | [`eosim/analysis/`](../../eosim/analysis/) | Power, thermal, timing, safety and security helper models | [S15](#s15-analysis-helpers-eosimanalysis) |
| GUI | [`eosim/gui/`](../../eosim/gui/) | Tkinter application, panels and 33 renderer modules (32 domain renderers and one generic) | [S16](#s16-gui-eosimgui) |
| Digital twin | [`eosim/digital_twin/twin.py`](../../eosim/digital_twin/twin.py) | State mirror and prediction over a simulator | [S17](#s17-digital-twin-eosimdigital_twin) |
| Small libraries | [`eosim/codegen/`](../../eosim/codegen/), [`eosim/network/`](../../eosim/network/), [`eosim/i18n/`](../../eosim/i18n/), [`eosim/plugins/`](../../eosim/plugins/), [`eosim/config/`](../../eosim/config/) | Code generation, network topology model, translations (10 locale files), plugin base and loader, environment configuration | [S18](#s18-code-generation-eosimcodegen) to [S22](#s22-environment-configuration-eosimconfig) |
| Test suites | [`tests/`](../../tests/) | pytest suites: unit, integration, functional, simulation, performance; YAML scenarios | [S23](#s23-test-suites-tests) |
| CI workflows | [`.github/workflows/`](../../.github/workflows/) | 14 workflow files | [S24](#s24-ci-workflows-githubworkflows) |
| Packaging and container | [`pyproject.toml`](../../pyproject.toml), [`Dockerfile`](../../Dockerfile), [`docker-compose.yml`](../../docker-compose.yml), [`Makefile`](../../Makefile), [`server.json`](../../server.json), [`run_all_tests.py`](../../run_all_tests.py) | Python distribution, container image, local task runner, MCP registry metadata | [S25](#s25-packaging-container-and-task-runner) |
| Enterprise templates | [`enterprise/`](../../enterprise/) | Helm chart, Kubernetes manifest, alternative Dockerfile and Compose file | [S26](#s26-enterprise-deployment-templates-enterprise) |
| Client shells | [`extension/`](../../extension/), [`mobile/`](../../mobile/), [`android/`](../../android/), [`ios/`](../../ios/) | Browser extension, PWA pages, Android build configuration, iOS API client | [S27](#s27-client-shells-extension-mobile-android-ios) |
| Documentation | [`docs/`](../), [`mkdocs.yml`](../../mkdocs.yml) | Guides, references, design notes, book, wiki and site sources | [S28](#s28-documentation-collection-docs) |
| Agent process documents and skills | [`.ai/`](../../.ai/), [`AGENTS.md`](../../AGENTS.md), [`CLAUDE.md`](../../CLAUDE.md), [`skills/`](../../skills/), [`llms.txt`](../../llms.txt) | Role files and working rules for coding agents; MCP and flash-debug skills; LLM index files | [S29](#s29-agent-process-documents-and-skills) |
| Examples | [`examples/`](../../examples/) | Cluster demo YAML | [S30](#s30-examples-examples) |
| Promotional media | [`promo/`](../../promo/) | Scene and audio generators for the promo video | [S31](#s31-promotional-media-promo) |
| Committed outputs | [`coverage.json`](../../coverage.json), [`out/logs/stm32f4.log`](../../out/logs/stm32f4.log) | Generated files tracked in Git | [S32](#s32-committed-generated-outputs) |

## Subsystems

Each subsection gives path, responsibility, public interface, internal structure, dependencies and the tests that exist for it. "Design home" names the place the organisation design gives the subsystem (component catalog cluster, capability register entry or backlog item); "none" means the design does not place it, and the [README traceability table](README.md#design-flow-traceability) records that as a gap.

```mermaid
flowchart TB
  subgraph surfaces["Surfaces"]
    S01["S01 CLI"]
    S10["S10 MCP server"]
    S11["S11 REST and WebSocket API"]
    S16["S16 GUI"]
  end
  subgraph model["Model and data"]
    S02["S02 core model"]
    S03["S03 platform data"]
  end
  subgraph run["Execution"]
    S04["S04 engine backends"]
    S05["S05 native engine"]
    S06["S06 domain simulators"]
    S07["S07 QEMU clients"]
  end
  subgraph verify["Verification outputs"]
    S08["S08 checks and scenarios"]
    S09["S09 artifacts"]
  end
  subgraph integ["Integrations"]
    S12["S12 HIL adapters"]
    S13["S13 external bridges"]
    S14["S14 EoS and ecosystem runners"]
  end
  subgraph libs["Libraries"]
    S15["S15 analysis"]
    S17["S17 digital twin"]
    S18_22["S18 to S22 codegen, network, i18n, plugins, config"]
  end
  S01 --> S02
  S02 --> S03
  S01 --> S04
  S01 --> S05
  S01 --> S08
  S01 --> S12
  S01 --> S13
  S01 --> S14
  S10 -- "subprocess" --> S01
  S10 --> S14
  S11 --> S06
  S16 --> S05
  S16 --> S06
  S04 --> S05
  S04 --> S07
  S04 --> S13
  S05 --> S06
  S08 --> S04
  S09 --> S04
  S12 --> S07
  S17 --> S06
```

### S01 CLI (`eosim/cli/`)

- **Path.** [`eosim/cli/main.py`](../../eosim/cli/main.py) (1317 lines), [`eosim/cli/__init__.py`](../../eosim/cli/__init__.py); entry point `eosim = "eosim.cli.main:cli"` in [`pyproject.toml`](../../pyproject.toml) and `python -m eosim` ([`eosim/__main__.py`](../../eosim/__main__.py)).
- **Responsibility.** The single user and CI entry point. Resolves platform directories (`_resolve_platforms_dir`, `_find_platform`, `_load_registry`), launches runs through its own launchers, and dispatches to every other subsystem.
- **Public interface.** Top-level commands `list`, `list-platforms`, `search`, `stats`, `info`, `run`, `simulate`, `test`, `validate`, `artifact`, `doctor`, `ecosystem`, `gui`, `api`; groups `domain` (`list`, `info`), `modeling` (`list`, `info`), `eos` (`find`, `build`, `test`, `test-suite`), `hil` (`detect`, `connect`, `flash`, `monitor`), `bridge` (`status`, `xplane connect`, `gazebo connect`, `openfoam run`) and `simulator` (`list`, `products`, `run`). Options that change evidence are listed under [Public interfaces](#cli).
- **Internal structure.** Run launchers `_run_qemu`, `_run_renode` and `_run_eosim` with helpers `_qemu_firmware_args`, `_find_qemu`, `_espressif_tools_dir` and `_partial_output`. `simulate` is an alias that calls the same launchers; its `--nested-install` flag only prints a message. `test` is the only command that goes through `get_engine()` ([S04](#s04-engine-backends-eosimenginebackendpy)) and `run_checks()` ([S08](#s08-runtime-checks-and-scenarios-eosimtests)).
- **Dependencies.** click, PyYAML; lazy imports of [S02](#s02-core-model-eosimcore), [S04](#s04-engine-backends-eosimenginebackendpy), [S05](#s05-native-engine-eosimenginenative), [S11](#s11-rest-and-websocket-api-eosimapi), [S12](#s12-hil-adapters-eosimintegrations) to [S14](#s14-eos-and-ecosystem-runners-eosimintegrations), [S16](#s16-gui-eosimgui).
- **Tests.** [`tests/unit/test_cli.py`](../../tests/unit/test_cli.py), [`tests/unit/test_cli_commands.py`](../../tests/unit/test_cli_commands.py), [`tests/integration/test_cli_commands.py`](../../tests/integration/test_cli_commands.py).
- **Design home.** Simulation/HIL cluster; the CLI is the surface named by `architecture.md` §2 for `hil flash`.

```mermaid
flowchart LR
  cli["eosim (click group)"]
  cli --> reg["list, list-platforms, search, stats, info, validate"]
  cli --> runs["run, simulate"]
  cli --> test["test"]
  cli --> outs["artifact, doctor"]
  cli --> eos["eos: find, build, test, test-suite"]
  cli --> eco["ecosystem"]
  cli --> hil["hil: detect, connect, flash, monitor"]
  cli --> br["bridge: status, xplane, gazebo, openfoam"]
  cli --> sim["simulator: list, products, run"]
  cli --> cat["domain, modeling"]
  cli --> ui["gui, api"]
  runs --> launch["_run_qemu, _run_renode, _run_eosim"]
  test --> ge["get_engine().run() then run_checks()"]
```

### S02 Core model (`eosim/core/`)

- **Path.** [`eosim/core/`](../../eosim/core/): `platform.py`, `registry.py`, `schema.py`, `host.py`, `jobs.py`, `cluster.py`, `domains.py`, `modeling.py`, `__init__.py`.
- **Responsibility.** Typed model of a platform, the registry over all platforms, validation rules, host facts, and static catalogs used by the CLI, MCP server, REST API and GUI.
- **Public interface.** `Platform`, `RuntimeConfig`, `QemuConfig`, `BootConfig`, `discover_platforms()` ([`platform.py`](../../eosim/core/platform.py)); `PlatformRegistry` with `from_dict`, `count`, `all`, `get`, `filter`, `group_by`, `search`, `stats`, `vendors`, `arches`, `classes` ([`registry.py`](../../eosim/core/registry.py)); `validate_platform()` and the lists `VALID_ARCHES`, `VALID_ENGINES`, `VALID_DOMAINS`, `VALID_MODELING`, `VALID_CLASSES` ([`schema.py`](../../eosim/core/schema.py)); `HostEnvironment.detect`, `resolve_binary`, `resolve_renode` ([`host.py`](../../eosim/core/host.py)); `JobQueue.submit`, `get`, `list_jobs`, `update` ([`jobs.py`](../../eosim/core/jobs.py)); `Cluster.from_yaml`, `Cluster.validate` ([`cluster.py`](../../eosim/core/cluster.py)); `list_domains`, `get_domain`, `suggest_platforms` ([`domains.py`](../../eosim/core/domains.py)); `list_modeling_methods`, `get_modeling`, `validate_modeling_for_engine` ([`modeling.py`](../../eosim/core/modeling.py)).
- **Internal structure.** `validate_platform()` requires `name`, `arch` and `engine` and checks each enumerated field against its list. `VALID_ENGINES` holds 13 names (`renode`, `qemu`, `eosim`, `xplane`, `gazebo`, `openfoam`, `carla`, `airsim`, `verilator`, `matlab`, `ros2`, `ns3`, `omnet`); `get_engine()` dispatches only some of them by name and also accepts `qemu-live`, which the list does not contain ([S04](#s04-engine-backends-eosimenginebackendpy)). `JobQueue` and `Cluster` have no caller in `eosim/` outside their own modules at 03c8820.
- **Dependencies.** PyYAML; standard library.
- **Tests.** [`tests/unit/test_core.py`](../../tests/unit/test_core.py) (also `JobQueue` and `Cluster`), [`tests/unit/test_platform_schema.py`](../../tests/unit/test_platform_schema.py), [`tests/unit/test_new_domains.py`](../../tests/unit/test_new_domains.py), [`tests/integration/test_platform_pipeline.py`](../../tests/integration/test_platform_pipeline.py).
- **Design home.** Register L01 (board support manager, EoSim co-owner): "descriptor alone does not qualify a BSP". Target: descriptors derived from EC04 board facts with a board ID (ADR-206, EI34).

### S03 Platform data (`eosim/platforms/`)

- **Path.** [`eosim/platforms/`](../../eosim/platforms/) (161 `platform.yml`, 46 `tests.yml`); variant files [`arm-mcu/nrf52.yml`](../../eosim/platforms/arm-mcu/nrf52.yml), [`arm-mcu/rp2040.yml`](../../eosim/platforms/arm-mcu/rp2040.yml), [`arm64/eos.yml`](../../eosim/platforms/arm64/eos.yml), [`riscv64/eos.yml`](../../eosim/platforms/riscv64/eos.yml); templates [`templates/arm64-board.yml`](../../eosim/platforms/templates/arm64-board.yml), [`templates/mcu-board.yml`](../../eosim/platforms/templates/mcu-board.yml).
- **Responsibility.** Hand-written descriptors: identity, architecture, preferred engine, class, vendor, QEMU machine and CPU, boot asset paths, runtime settings, and optional checks.
- **Public interface.** The YAML shape read by `Platform.from_yaml` (fields in [DATA-FLOW.md](DATA-FLOW.md#data-objects-and-formats)); packaged as package data (`"eosim.platforms" = ["**/*.yml", "**/*.yaml", "**/*.resc", "**/*.repl"]` in [`pyproject.toml`](../../pyproject.toml)).
- **Internal structure.** Engines declared: 147 `eosim`, 10 `qemu`, 4 `renode`. The four Renode descriptors are [`arm-mcu`](../../eosim/platforms/arm-mcu/platform.yml), [`arm64`](../../eosim/platforms/arm64/platform.yml), [`raspi4`](../../eosim/platforms/raspi4/platform.yml) and [`riscv64`](../../eosim/platforms/riscv64/platform.yml); two name a `repl` or `resc` path and two name neither, and `git ls-files` lists no `.resc` or `.repl` file anywhere in the repository. Boot asset paths such as `images/arm64-Image` ([`arm64/platform.yml`](../../eosim/platforms/arm64/platform.yml)) point at files the repository does not contain.
- **Dependencies.** None at run time; validated by [S02](#s02-core-model-eosimcore).
- **Tests.** `validate-platforms` job in [`ci.yml`](../../.github/workflows/ci.yml); [`tests/unit/test_platform_schema.py`](../../tests/unit/test_platform_schema.py).
- **Design home.** Register L01; EC04 consumer; ADR-206 descriptor rule; EI34 board IDs; EI22 for the image a descriptor boots.

### S04 Engine backends (`eosim/engine/backend.py`)

- **Path.** [`eosim/engine/backend.py`](../../eosim/engine/backend.py) (563 lines), [`eosim/engine/peripherals.py`](../../eosim/engine/peripherals.py).
- **Responsibility.** Run one platform on one engine and return a `SimResult`.
- **Public interface.** `SimResult`; engine classes with `available()` and `run(platform, timeout, log_file)`: `RenodeEngine`, `QemuEngine`, `EoSimEngine`, `XPlaneEngine`, `GazeboEngine`, `OpenFOAMEngine`, `CARLAEngine`, `AirSimEngine`, `ROS2Engine`, `QemuLiveEngine` (with `qmp`, `gdb`, `state_bridge`, `pause`, `resume`, `step`, `stop`); `get_engine(platform)`. `PERIPHERAL_MODELS`, `generate_repl_peripherals()`, `list_peripherals()` in [`peripherals.py`](../../eosim/engine/peripherals.py) (8 Renode peripheral snippets).
- **Internal structure.** `get_engine()` returns the class named by `platform.engine` for `qemu-live`, `xplane`, `gazebo`, `openfoam`, `carla`, `airsim` and `ros2`; returns `EoSimEngine` or `RenodeEngine` only when available; otherwise returns `QemuEngine`. `RenodeEngine.run` and `QemuEngine.run` set `success` from the process return code and treat a `TimeoutExpired` as success (M04, see [ERROR-HANDLING.md](ERROR-HANDLING.md)). Bridge engines set `success` from a connection attempt.
- **Dependencies.** [S02](#s02-core-model-eosimcore), [S05](#s05-native-engine-eosimenginenative), [S07](#s07-qemu-protocol-clients-eosimengineqemu), [S13](#s13-external-simulator-bridges-eosimintegrations); external binaries `renode`, `qemu-system-*`.
- **Tests.** [`tests/unit/test_backend_engines.py`](../../tests/unit/test_backend_engines.py) (43 tests, including `test_timeout_counts_as_success`), [`tests/unit/test_qemu_engine.py`](../../tests/unit/test_qemu_engine.py), [`tests/unit/test_engines_and_integrations.py`](../../tests/unit/test_engines_and_integrations.py), [`tests/unit/test_docs_engine_and_simresult.py`](../../tests/unit/test_docs_engine_and_simresult.py).
- **Design home.** Simulation/HIL cluster ("models, fixtures, test vectors to scope-labelled evidence"); EB:B11 capability negotiation; EI04 timeout semantics.

### S05 Native engine (`eosim/engine/native/`)

- **Path.** [`eosim/engine/native/__init__.py`](../../eosim/engine/native/__init__.py), [`cpu/`](../../eosim/engine/native/cpu/__init__.py), [`memory/`](../../eosim/engine/native/memory/__init__.py), [`bus/`](../../eosim/engine/native/bus/__init__.py), [`peripherals/`](../../eosim/engine/native/peripherals/) (26 modules plus `__init__.py`).
- **Responsibility.** A pure-Python behavioural machine that loads a binary, steps a small ARM instruction subset and exposes peripheral state; host for the domain simulators.
- **Public interface.** `VirtualMachine` with `add_peripheral`, `load_firmware(path, addr=0x08000000)`, `load_binary`, `run(max_cycles, timeout_s)` (returns `success`, `reason`, `cycles` and related fields), `get_uart_output`, `get_status`, `dump_state`. `CPUState`, `CPUSimulator` (`reset`, `step`, `run`, `trace_log`); `MemoryRegion`, `MemoryBus` (`add_region`, `add_io_handler`, `read8`, `read32`, `write8`, `write32`, `load_binary`, `dump`); `UARTDevice`, `GPIODevice`, `TimerDevice`, `SPIDevice`, `I2CDevice`, `InterruptController`.
- **Internal structure.** Fixed memory map set in `VirtualMachine`: flash at `0x08000000` (read-only), RAM at `0x20000000`, `uart0` at `0x40000000`, `gpio0` at `0x40010000`, `timer0` at `0x40020000`, `spi0` at `0x40030000`, `i2c0` at `0x40040000`, `nvic` at `0xE000E000`. Domain peripherals (sensors, actuators, buses, wireless, composites, Thread) live in the `peripherals/` modules. The register maps are written by hand; none is generated from a hardware/software interface record (EC04).
- **Dependencies.** Standard library only.
- **Tests.** [`tests/unit/test_native_engine_execution.py`](../../tests/unit/test_native_engine_execution.py), [`tests/unit/test_peripheral_registers.py`](../../tests/unit/test_peripheral_registers.py), [`tests/unit/test_new_peripherals.py`](../../tests/unit/test_new_peripherals.py), [`tests/unit/test_pressure_sensor_above_ceiling.py`](../../tests/unit/test_pressure_sensor_above_ceiling.py), [`tests/simulation/test_emulation_simulation.py`](../../tests/simulation/test_emulation_simulation.py).
- **Design home.** Simulation/HIL cluster ("models"); EC04 consumer (target); the hardware reference places "simulation models / register tests" downstream of the HSI specification ([hardware-engineering-reference.md](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/baseline/hardware-engineering-reference.md), HSI section).

```mermaid
flowchart LR
  fw["firmware file"] --> load["VirtualMachine.load_firmware"]
  load --> flash["MemoryRegion flash 0x08000000"]
  vm["VirtualMachine.run(max_cycles, timeout_s)"] --> cpu["CPUSimulator.step"]
  cpu --> bus["MemoryBus read/write"]
  bus --> flash
  bus --> ram["MemoryRegion ram 0x20000000"]
  bus --> io["io handlers"]
  io --> uart["UARTDevice 0x40000000"]
  io --> gpio["GPIODevice 0x40010000"]
  io --> timer["TimerDevice 0x40020000"]
  io --> spi["SPIDevice 0x40030000"]
  io --> i2c["I2CDevice 0x40040000"]
  io --> nvic["InterruptController 0xE000E000"]
  vm --> res["result: success, reason, cycles"]
  sims["domain simulators (S06)"] -- "tick() reads and writes peripherals" --> io
```

### S06 Domain simulators (`eosim/engine/native/simulators/`)

- **Path.** [`eosim/engine/native/simulators/__init__.py`](../../eosim/engine/native/simulators/__init__.py) and 52 simulator modules (for example [`vehicle.py`](../../eosim/engine/native/simulators/vehicle.py), [`medical.py`](../../eosim/engine/native/simulators/medical.py), [`bci.py`](../../eosim/engine/native/simulators/bci.py), [`thread.py`](../../eosim/engine/native/simulators/thread.py)).
- **Responsibility.** Product-level behavioural models on top of a `VirtualMachine`: each sets up domain peripherals, advances state per tick and supports named scenarios.
- **Public interface.** `BaseSimulator` (`setup`, `tick`, `get_state`, `get_peripherals`, `get_status_text`, `reset`; class attributes `PRODUCT_TYPE`, `DISPLAY_NAME`); `SIMULATOR_MAP` (171 product-type keys mapped to 52 classes plus `BaseSimulator` for `vbox_test`); `SimulatorFactory.create(product_type, vm)`, `SimulatorFactory.list_simulators()`.
- **Internal structure.** One class per domain (vehicle, V2X, drone, HVAC, elevator, traffic, water, oil and gas, logistics, AR/VR, cybersecurity, quantum, sports, forestry, fisheries, Android, iOS and others). The BCI simulator is the only one with electrode-fault and stale-data injection ([`bci.py`](../../eosim/engine/native/simulators/bci.py), specified in [`docs/bci-harness-spec.md`](../bci-harness-spec.md)). The Thread border-router simulator is specified in [`docs/thread-border-router.md`](../thread-border-router.md).
- **Dependencies.** [S05](#s05-native-engine-eosimenginenative).
- **Tests.** `simulator-smoke` job in [`ci.yml`](../../.github/workflows/ci.yml) (10 ticks of every `SIMULATOR_MAP` key); [`tests/unit/test_new_simulators.py`](../../tests/unit/test_new_simulators.py), [`tests/unit/test_all_products.py`](../../tests/unit/test_all_products.py), per-domain files such as [`test_mining_gas_trip.py`](../../tests/unit/test_mining_gas_trip.py), [`test_oil_gas_esd.py`](../../tests/unit/test_oil_gas_esd.py), [`test_traffic_simulator.py`](../../tests/unit/test_traffic_simulator.py), [`test_thread_border_router.py`](../../tests/unit/test_thread_border_router.py); [`tests/simulation/test_bci_harness.py`](../../tests/simulation/test_bci_harness.py).
- **Design home.** Simulation/HIL cluster ("models"); end-to-end flow stage 5 ("fault injection exists only in the BCI simulator", EB:B11). Domain packages (L10) own intended use; EI31 asks any HIL-through-EoSim plan to name an EoSim descriptor, fixture and job.

```mermaid
flowchart TB
  factory["SimulatorFactory.create(product_type, vm)"] --> map["SIMULATOR_MAP: 171 keys"]
  map --> base["BaseSimulator"]
  base --> auto["vehicle, v2x, rover, railway, traffic"]
  base --> air["aircraft, drone, launch_vehicle, satellite, aerodynamics"]
  base --> ind["industrial, oil_gas, mining, nuclear, energy, smart_grid, water, hvac, elevator"]
  base --> health["medical, physiology, wearable, bci"]
  base --> cons["camera, speaker, printer, media, gaming, ar_vr, android, ios"]
  base --> net["iot, network, telecom, thread, cybersecurity"]
  base --> other["agriculture, forestry, fisheries, maritime, submarine, construction, logistics, retail, finance, education, sports, smart_city, weather, defense, quantum, robot"]
  base --> vm["VirtualMachine peripherals (S05)"]
```

### S07 QEMU protocol clients (`eosim/engine/qemu/`)

- **Path.** [`qmp_client.py`](../../eosim/engine/qemu/qmp_client.py), [`gdb_client.py`](../../eosim/engine/qemu/gdb_client.py), [`elf_loader.py`](../../eosim/engine/qemu/elf_loader.py), [`state_bridge.py`](../../eosim/engine/qemu/state_bridge.py).
- **Responsibility.** Talk to a running QEMU (QMP) or any GDB remote stub (QEMU or OpenOCD), parse ELF files, and mirror target registers and memory into the native model for display.
- **Public interface.** `QMPClient` (`connect_tcp`, `connect_unix`, `execute`, `stop`, `cont`, `system_reset`, `query_status`, `query_cpus`, `hmp_command`, `read_memory`, `on_event`), `QMPError`; `GDBRemoteClient` (`connect`, `read_all_registers`, `read_memory`, `write_memory`, `set_breakpoint`, `set_watchpoint`, `step`, `continue_execution`, `halt`, `detach`), `GDBError`; `parse_elf`, `parse_elf_bytes`, `ELFInfo`; `TargetStateBridge` (`read_registers`, `read_memory`, `update_cpu_state`, `poll_once`, `start_polling`, `stop_polling`).
- **Internal structure.** Socket clients with explicit timeouts (5 s default connect).
- **Dependencies.** Standard library; used by `QemuLiveEngine` ([S04](#s04-engine-backends-eosimenginebackendpy)) and `HILSession` ([S12](#s12-hil-adapters-eosimintegrations)).
- **Tests.** [`tests/unit/test_qemu_protocol_clients.py`](../../tests/unit/test_qemu_protocol_clients.py).
- **Design home.** Register S2-24 eDebug (via L06, "EoSim/lab") and S2-25 eTrace (via E07) at engineering scope.

### S08 Runtime checks and scenarios (`eosim/tests/`)

- **Path.** [`eosim/tests/runner.py`](../../eosim/tests/runner.py), [`eosim/tests/scenarios.py`](../../eosim/tests/scenarios.py).
- **Responsibility.** Decide pass or fail of individual checks against a captured run.
- **Public interface.** `CheckResult(name, passed, message)`, `load_checks(platform_dir)`, `run_checks(sim_result, checks)`; `load_scenario(path)`, `run_scenario(scenario, sim_stdout, duration)`.
- **Internal structure.** `run_checks` knows four check types (`serial_contains`, `exit_code`, `timeout`, `boot_success`); any other type is a failed check. `run_scenario` knows four step types (`wait_for`, `assert_no`, `timing`, `count_matches`) and silently ignores other types. `run_scenario` has no caller in `eosim/`.
- **Dependencies.** PyYAML; `SimResult` from [S04](#s04-engine-backends-eosimenginebackendpy).
- **Tests.** [`tests/unit/test_core.py`](../../tests/unit/test_core.py), [`tests/integration/test_scenario_runner.py`](../../tests/integration/test_scenario_runner.py); scenario fixtures [`tests/scenarios/full_boot.yml`](../../tests/scenarios/full_boot.yml), [`tests/scenarios/rtos_boot.yml`](../../tests/scenarios/rtos_boot.yml).
- **Design home.** Register F07 (test orchestration): "run nonempty deterministic test suites, negative tests"; EC06 result semantics (target).

### S09 Artifacts (`eosim/artifacts/`)

- **Path.** [`eosim/artifacts/manager.py`](../../eosim/artifacts/manager.py), [`eosim/artifacts/__init__.py`](../../eosim/artifacts/__init__.py).
- **Responsibility.** Write a run report and JUnit XML.
- **Public interface.** `collect_artifacts(result, output_dir="out/artifacts")`, `generate_junit(results, output="out/reports/junit.xml")`.
- **Internal structure.** The report holds platform, engine, success, boot flag, duration, timestamp and artifact paths. Neither function has a caller in `eosim/` outside the package itself.
- **Dependencies.** `SimResult` ([S04](#s04-engine-backends-eosimenginebackendpy)).
- **Tests.** [`tests/unit/test_core.py`](../../tests/unit/test_core.py) calls both functions directly.
- **Design home.** EC06 producer (target); ADR-208 rule 2.

### S10 MCP server (`eosim/mcp/`)

- **Path.** [`eosim/mcp/server.py`](../../eosim/mcp/server.py), [`eosim/mcp/tools.py`](../../eosim/mcp/tools.py) (1075 lines), [`eosim/mcp/__main__.py`](../../eosim/mcp/__main__.py), [`eosim/mcp/__init__.py`](../../eosim/mcp/__init__.py); registry metadata [`server.json`](../../server.json).
- **Responsibility.** Expose a bounded agent tool surface over stdio.
- **Public interface.** JSON-RPC methods `server/discover`, `tools/list`, `tools/call`, `ping`; 8 tools (table under [Public interfaces](#mcp-server-stdio)); Python functions `list_tools()`, `call_tool(name, arguments)`, `set_platforms_dir(path)`.
- **Internal structure.** `server.py` frames messages, enforces `_meta` on id-bearing requests and adds `serverInfo` `_meta` to results (`PROTOCOL_VERSION = "2026-07-28"`, `SERVER_NAME = "eosim-mcp"`, `SERVER_VERSION = "0.1.0"`). `tools.py` holds the `TOOLS` table (description, `inputSchema`, handler), `_validate_schema`, `_coerce_integers`, a session-id pattern, an offline pcap reader (`_read_pcap`, `NET_CAPTURE_MAX_PACKETS = 1000`) and the tool functions. `sim_build` imports `build_eos` and `find_eos_source` from [S14](#s14-eos-and-ecosystem-runners-eosimintegrations); no module under `eosim/mcp/` imports the HIL adapters ([S12](#s12-hil-adapters-eosimintegrations)). `gpio_poke` appends to a `.gpio.jsonl` control file; no module in `eosim/` reads that file at 03c8820 (search for `gpio.jsonl`).
- **Dependencies.** Standard library; [S01](#s01-cli-eosimcli) as a subprocess (`python -m eosim run`); [S02](#s02-core-model-eosimcore); [S14](#s14-eos-and-ecosystem-runners-eosimintegrations).
- **Tests.** [`tests/unit/test_mcp_server.py`](../../tests/unit/test_mcp_server.py), [`tests/unit/test_mcp_conformance_2026_07_28.py`](../../tests/unit/test_mcp_conformance_2026_07_28.py); `server.json` validated by [`server-json.yml`](../../.github/workflows/server-json.yml).
- **Design home.** `architecture.md` §2 EoSim row ("stdio MCP server (8 tools)"); EB:B11 criterion 4; Z3 callers under EI14; no contract row (EI29).

```mermaid
sequenceDiagram
  participant C as MCP client (Z3)
  participant S as server.handle_message
  participant T as tools.call_tool
  participant H as tool handler
  C->>S: JSON-RPC line
  S->>S: parse (-32700), envelope (-32600), method (-32601), _meta (-32602)
  S->>T: tools/call name + arguments
  T->>T: lookup in TOOLS, _validate_schema, _coerce_integers
  T->>H: handler(arguments)
  H-->>T: dict (dry-run plan by default)
  T-->>S: result, or ok false with error
  S-->>C: result + serverInfo _meta
```

### S11 REST and WebSocket API (`eosim/api/`)

- **Path.** [`eosim/api/server.py`](../../eosim/api/server.py), [`eosim/api/routes.py`](../../eosim/api/routes.py), [`eosim/api/websocket.py`](../../eosim/api/websocket.py).
- **Responsibility.** HTTP access to the registry, catalogs and in-memory simulations.
- **Public interface.** `EoSimAPIServer` (`create_app`, `run`, `add_simulation`, `get_simulation`, `list_simulations`, `uptime`), module-level `create_app()` and `app` for Uvicorn; `register_routes(app, server)` with the routes in [Public interfaces](#rest-and-websocket-api); `SimulationWebSocket.register(app)`.
- **Internal structure.** `create_app` adds CORS and GZip middleware and the routes. Simulations live in a process-local dictionary filled only by `add_simulation`. `SimulationWebSocket` is not imported by any module under `eosim/`.
- **Dependencies.** Optional extra `api` (fastapi, uvicorn); [S02](#s02-core-model-eosimcore), [S06](#s06-domain-simulators-eosimenginenativesimulators), [S22](#s22-environment-configuration-eosimconfig).
- **Tests.** [`tests/unit/test_api_routes.py`](../../tests/unit/test_api_routes.py), [`tests/unit/test_production.py`](../../tests/unit/test_production.py); no test covers `SimulationWebSocket`.
- **Design home.** `architecture.md` §2 EoSim row ("REST/WebSocket API"); no contract row (EI29).

### S12 HIL adapters (`eosim/integrations/`)

- **Path.** [`openocd.py`](../../eosim/integrations/openocd.py), [`serial_bridge.py`](../../eosim/integrations/serial_bridge.py), [`hil_session.py`](../../eosim/integrations/hil_session.py).
- **Responsibility.** Drive a physical target on the bench: program, halt, resume, reset, read registers and memory, and exchange serial data.
- **Public interface.** `OpenOCDManager` (`find_openocd`, `available`, `launch`, `flash`, `halt`, `resume`, `reset`, `reset_halt`, `gdb_port`, `is_running`, `get_status`, `stop`), `OpenOCDError`, `ADAPTER_CONFIGS`, `TARGET_CONFIGS`; `SerialBridge` (`sanitize_input`, `list_ports`, `detect_dev_boards`, `connect`, `set_on_receive`, `write`, `write_bytes`, `start_reading`, `stop_reading`, `inject_into_vm`, `disconnect`); `HILSession` (`start`, `flash`, `halt`, `resume`, `reset`, `read_registers`, `read_memory`, `set_serial_callback`, `send_serial`, `get_state`).
- **Internal structure.** `HILSession` composes `OpenOCDManager`, `GDBRemoteClient` ([S07](#s07-qemu-protocol-clients-eosimengineqemu)), `TargetStateBridge` and `SerialBridge`. Tcl arguments to OpenOCD are passed through `_tcl_word`. The CLI `hil` group ([S01](#s01-cli-eosimcli)) is the only caller in `eosim/`.
- **Dependencies.** External OpenOCD binary and debug adapter; optional extra `hil` (pyserial).
- **Tests.** [`tests/unit/test_engines_and_integrations.py`](../../tests/unit/test_engines_and_integrations.py), [`tests/unit/test_cli_commands.py`](../../tests/unit/test_cli_commands.py); no test runs against a physical target.
- **Design home.** Register F08 (HIL testing), L06 (hardware diagnostics), L11 (hardware test automation), HW30; hardware reference "Hardware test runner: EoSim/HIL and ebuild"; EI21 programming owner; EB:B11 bench-device lease.

```mermaid
flowchart LR
  cli["eosim hil detect, connect, flash, monitor"] --> sess["HILSession"]
  cli --> ocd["OpenOCDManager"]
  sess --> ocd
  sess --> gdb["GDBRemoteClient (S07)"]
  sess --> bridge["TargetStateBridge (S07)"]
  sess --> ser["SerialBridge"]
  ocd -- "process + Tcl commands" --> openocd["openocd binary"]
  openocd --> probe["debug adapter"]
  probe --> board["physical target"]
  ser -- "pyserial" --> board
  gdb -- "GDB remote port" --> openocd
```

### S13 External simulator bridges (`eosim/integrations/`)

- **Path.** [`xplane.py`](../../eosim/integrations/xplane.py), [`gazebo.py`](../../eosim/integrations/gazebo.py), [`openfoam.py`](../../eosim/integrations/openfoam.py), [`carla.py`](../../eosim/integrations/carla.py), [`airsim.py`](../../eosim/integrations/airsim.py), [`ros2.py`](../../eosim/integrations/ros2.py), [`rover_ros2.py`](../../eosim/integrations/rover_ros2.py), [`ns3.py`](../../eosim/integrations/ns3.py), [`matlab.py`](../../eosim/integrations/matlab.py), [`verilator.py`](../../eosim/integrations/verilator.py), [`docker_sim.py`](../../eosim/integrations/docker_sim.py).
- **Responsibility.** Co-simulation adapters to tools outside the repository.
- **Public interface.** `XPlaneConnection`, `GazeboConnection`, `OpenFOAMRunner`, `CARLAConnection`, `AirSimConnection`, `ROS2Bridge` (`connect(timeout, transport)` with `auto`, `rclpy` and opt-in `loopback` transports, `publish`, `subscribe`, `spin_once`), `RoverTopicAdapter`, `rover_odometry`, `NS3Bridge`, `MATLABBridge`, `VerilatorBridge` (VCD reader), `DockerSimRunner`.
- **Internal structure.** Each adapter probes its tool and returns `False` or an error when it is absent. The `loopback` ROS 2 transport is an in-process bus and is documented in the module as not ROS wire compatible ([`ros2.py`](../../eosim/integrations/ros2.py)).
- **Dependencies.** External tools (X-Plane, Gazebo, OpenFOAM, CARLA, AirSim, ROS 2 `rclpy`, ns-3, MATLAB, Verilator outputs, Docker).
- **Tests.** [`tests/unit/test_integrations.py`](../../tests/unit/test_integrations.py) (X-Plane, Gazebo, OpenFOAM), [`tests/unit/test_ros2_bridge.py`](../../tests/unit/test_ros2_bridge.py), [`tests/unit/test_engines_and_integrations.py`](../../tests/unit/test_engines_and_integrations.py).
- **Design home.** Simulation/HIL cluster ("co-simulation" in `architecture.md` §2); EB:B16 for ROS 2.

### S14 EoS and ecosystem runners (`eosim/integrations/`)

- **Path.** [`eos_runner.py`](../../eosim/integrations/eos_runner.py), [`ecosystem.py`](../../eosim/integrations/ecosystem.py) (810 lines).
- **Responsibility.** Build and test an EoS source tree with CMake and CTest; discover every Git repository in a workspace, detect its build systems and run its suites.
- **Public interface.** `find_eos_source`, `find_cmake`, `build_eos`, `run_eos_tests`, `run_eosuite_tests`, `EosTestResult`, `EosTestSuite`; `find_repos`, `detect_kinds`, `detect_components`, `detect_kind`, `test_c_repo`, `test_python_repo`, `RepoTestResult`, `EcosystemReport`, statuses `PASS`, `FAIL`, `SKIP`, `ERROR`, `DEPS`.
- **Internal structure.** Workspace discovery by inspection (any immediate subdirectory with `.git`), nested component detection to depth 4, 900 s build and test timeouts; SKIP and DEPS are reported apart from PASS.
- **Dependencies.** CMake, compilers and Python of the host; source trees of other organisation repositories (eos, eApps and every repository in the workspace).
- **Tests.** [`tests/unit/test_eos_runner.py`](../../tests/unit/test_eos_runner.py), [`tests/unit/test_ecosystem_runner.py`](../../tests/unit/test_ecosystem_runner.py).
- **Design home.** None. The design gives native builds to ebuild (EP4) and composition to embeddedos-stack (ADR-203); it does not mention a cross-repository build and test runner in EoSim. Recorded as a gap below.

### S15 Analysis helpers (`eosim/analysis/`)

- **Path.** [`power.py`](../../eosim/analysis/power.py), [`thermal.py`](../../eosim/analysis/thermal.py), [`timing.py`](../../eosim/analysis/timing.py), [`safety.py`](../../eosim/analysis/safety.py), [`security.py`](../../eosim/analysis/security.py).
- **Responsibility.** Arithmetic models over declared parameters.
- **Public interface.** `PowerProfile`, `PowerAnalyzer` (`add_profile`, `measure`, `estimate_battery_life`); `ThermalModel` (`step`, `steady_state`, `time_to_limit`); `WCETAnalyzer` (`add_task`, `utilization`, `schedulable`, `report`); `SafetyRequirement`, `SafetyAnalyzer` (`add_requirement`, `verify`, `coverage`, `report`); `ThreatModel`, `SecurityAnalyzer` (`add_threat`, `mitigate`, `risk_score`, `report`).
- **Internal structure.** `PowerAnalyzer.measure` computes power from the declared voltage and current of a profile; nothing is measured on hardware. No CLI command calls these classes.
- **Dependencies.** Standard library.
- **Tests.** [`tests/unit/test_analysis.py`](../../tests/unit/test_analysis.py), [`tests/unit/test_thermal_time_to_limit.py`](../../tests/unit/test_thermal_time_to_limit.py).
- **Design home.** Register L05 (power profiling, "measure actual ... power") and E07 (performance monitoring) name EoSim/lab as co-owner; these helpers do not measure. EOSIM-04 and EI16 for the standard names in the docstrings.

### S16 GUI (`eosim/gui/`)

- **Path.** [`tk_app.py`](../../eosim/gui/tk_app.py) (973 lines), [`simulator_app.py`](../../eosim/gui/simulator_app.py), [`product_templates.py`](../../eosim/gui/product_templates.py) (1080 lines), [`renderers/`](../../eosim/gui/renderers/) (33 modules), [`widgets/`](../../eosim/gui/widgets/) (7 modules).
- **Responsibility.** Desktop view of a native VM and a domain simulator.
- **Public interface.** `eosim gui [platform]`; `PRODUCT_CATALOG` and `get_template()` in [`product_templates.py`](../../eosim/gui/product_templates.py); widget classes such as `TkBuildPanel`, `TkPeripheralPanel` ([`widgets/build_panel.py`](../../eosim/gui/widgets/build_panel.py)), CPU, GPIO, memory, UART and 3D viewers.
- **Internal structure.** The "build panel" selects peripherals for a product template; it does not run a build tool (no subprocess call in `eosim/gui/`).
- **Dependencies.** Tkinter (standard library, not declared); [S05](#s05-native-engine-eosimenginenative), [S06](#s06-domain-simulators-eosimenginenativesimulators).
- **Tests.** [`tests/unit/test_gui.py`](../../tests/unit/test_gui.py), [`tests/unit/test_new_gui.py`](../../tests/unit/test_new_gui.py), [`tests/unit/test_arvr_render_fps.py`](../../tests/unit/test_arvr_render_fps.py).
- **Design home.** None specific; the design names EoStudio as the engineering IDE. The GUI is an engineering-plane viewer and not a runtime component.

### S17 Digital twin (`eosim/digital_twin/`)

- **Path.** [`eosim/digital_twin/twin.py`](../../eosim/digital_twin/twin.py).
- **Responsibility.** Keep a bounded history of a simulator's state and project future states.
- **Public interface.** `DigitalTwin(name, simulator)` with `sync`, `get_history`, `predict(steps)`, `export_json`, `status`.
- **Internal structure.** `sync` records `simulator.get_state()` with a timestamp; `predict` ticks the same simulator object. There is no input from a physical device, so no distinction between desired, reported, predicted and measured state exists.
- **Dependencies.** A simulator from [S06](#s06-domain-simulators-eosimenginenativesimulators).
- **Tests.** [`tests/unit/test_analysis.py`](../../tests/unit/test_analysis.py), [`tests/unit/test_full_coverage.py`](../../tests/unit/test_full_coverage.py).
- **Design home.** Register I13 and S2-63 (eDB typed state, EoSim models, eFleet): "distinguish desired/reported state, simulated predictions and measured reality".

### S18 Code generation (`eosim/codegen/`)

- **Path.** [`eosim/codegen/generator.py`](../../eosim/codegen/generator.py).
- **Responsibility.** Emit peripheral driver source text from a template.
- **Public interface.** `CodeGenerator.generate_peripheral_driver(peripheral, language)`, `write_files(files_dict)`.
- **Internal structure.** String templates; no caller in `eosim/`.
- **Dependencies.** Standard library.
- **Tests.** [`tests/unit/test_full_coverage.py`](../../tests/unit/test_full_coverage.py).
- **Design home.** None. ADR-206 keeps HAL and drivers in `eos/hal` and `eos/drivers`; generated driver text here is not a driver home.

### S19 Network topology (`eosim/network/`)

- **Path.** [`eosim/network/topology.py`](../../eosim/network/topology.py).
- **Responsibility.** In-memory model of nodes and links with bandwidth and latency.
- **Public interface.** `NetworkNode`, `NetworkTopology` (`add_node`, `add_link`, `send_packet`, `get_topology`).
- **Internal structure.** Pure data model; no caller in `eosim/`.
- **Dependencies.** Standard library.
- **Tests.** [`tests/unit/test_analysis.py`](../../tests/unit/test_analysis.py), [`tests/unit/test_full_coverage.py`](../../tests/unit/test_full_coverage.py).
- **Design home.** Register V1038 (token reduction and network comparison, eAI/eNet/EoSim) asks for matched workload measurements; this model does not measure.

### S20 Translations (`eosim/i18n/`)

- **Path.** [`eosim/i18n/translator.py`](../../eosim/i18n/translator.py), [`eosim/i18n/locales/`](../../eosim/i18n/locales/) (10 JSON files).
- **Responsibility.** String lookup for user-facing text.
- **Public interface.** `Translator` (`t`, `lang`, `supported_languages`, `set_lang`), `get_translator`, `set_language`, `t`.
- **Internal structure.** `_SUPPORTED` lists `en`, `es`, `zh`, `hi`, `fr`, `ar`, `pt`, `de`, `ja`, `ko`.
- **Dependencies.** Standard library.
- **Tests.** [`tests/unit/test_i18n.py`](../../tests/unit/test_i18n.py).
- **Design home.** Not applicable (presentation detail).

### S21 Plugins (`eosim/plugins/`)

- **Path.** [`eosim/plugins/base.py`](../../eosim/plugins/base.py), [`eosim/plugins/loader.py`](../../eosim/plugins/loader.py).
- **Responsibility.** Hook interface for code that reacts to simulator ticks and scenario loads.
- **Public interface.** `PluginBase` (`on_load`, `on_unload`, `on_tick`, `on_scenario_load`, `get_info`); `PluginLoader` (`discover`, `load_all`, `unload_all`, `get_plugin`, `list_plugins`).
- **Internal structure.** No CLI command or server constructs a `PluginLoader` at 03c8820.
- **Dependencies.** Standard library.
- **Tests.** [`tests/unit/test_full_coverage.py`](../../tests/unit/test_full_coverage.py).
- **Design home.** Engineering path rules in `architecture.md` §5.2 ("native tool adapters, test interfaces") apply if it is wired (see [SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md)).

### S22 Environment configuration (`eosim/config/`)

- **Path.** [`eosim/config/production.py`](../../eosim/config/production.py), [`eosim/config/__init__.py`](../../eosim/config/__init__.py).
- **Responsibility.** Select endpoint constants from `EOSIM_ENV`.
- **Public interface.** `ENV`, `IS_PRODUCTION`, `IS_DEVELOPMENT`, `API_BASE`, `WS_BASE`, `DOCS_URL` and the `PRODUCTION_*` and `DEV_*` constants.
- **Internal structure.** Constants naming hosts under `eosim.io`; nothing in the repository evidences a hosted service ([SYSTEM-OVERVIEW.md](SYSTEM-OVERVIEW.md#current-state)).
- **Dependencies.** Standard library.
- **Tests.** [`tests/unit/test_production.py`](../../tests/unit/test_production.py).
- **Design home.** None. The design places EoSim in the engineering plane (EP5, Z5) and names no hosted EoSim service.

### S23 Test suites (`tests/`)

- **Path.** [`tests/unit/`](../../tests/unit/) (48 test modules), [`tests/integration/`](../../tests/integration/) (3), [`tests/functional/`](../../tests/functional/) (1), [`tests/simulation/`](../../tests/simulation/) (2), [`tests/performance/`](../../tests/performance/) (1), [`tests/scenarios/`](../../tests/scenarios/) (2 YAML), [`tests/conftest.py`](../../tests/conftest.py).
- **Responsibility.** Host-side tests of every subsystem; the per-subsystem test files are listed in each subsection above.
- **Public interface.** `python -m pytest tests/unit/` (CI), `python -m pytest tests/` (nightly and weekly), `make test-unit` and `make test-integration` ([`Makefile`](../../Makefile)), [`run_all_tests.py`](../../run_all_tests.py).
- **Internal structure.** QEMU and Renode paths are tested with a substituted `subprocess.run` ([`test_backend_engines.py`](../../tests/unit/test_backend_engines.py)); no test boots a real emulator or a physical target.
- **Dependencies.** pytest, pytest-cov (extra `dev`).
- **Tests.** Not applicable; run by [S24](#s24-ci-workflows-githubworkflows).
- **Design home.** Register F07; ADR-208 verification table (inverted timeout test in `ci.yml`).

### S24 CI workflows (`.github/workflows/`)

- **Path.** 14 files under [`.github/workflows/`](../../.github/workflows/); details in [EXECUTION-FLOW.md](EXECUTION-FLOW.md#build-test-and-release-flow).
- **Responsibility.** Lint, test, validate, build, release and publish.
- **Public interface.** Workflow names and job IDs (`ci.yml`: `lint`, `test`, `coverage`, `validate-platforms`, `simulator-smoke`, `docs`, `security`, `build`, `ci-summary`; `release.yml`: `validate`, `build`, `docs`, `docker`, `release`, `publish`).
- **Internal structure.** Four files use allowlisted names (`ci.yml`, `codeql.yml`, `scorecard.yml`, `release.yml`); ten are outside the allowlist ([EXECUTION-FLOW.md](EXECUTION-FLOW.md#build-test-and-release-flow)).
- **Dependencies.** GitHub-hosted runners; actions listed in [DEPENDENCY-GRAPH.md](DEPENDENCY-GRAPH.md#ci-actions-and-their-pins); `.github` reusable workflows.
- **Tests.** Not applicable.
- **Design home.** End-to-end flow "CI lanes"; EI18; diagram 07 node `TEST`.

### S25 Packaging, container and task runner

- **Path.** [`pyproject.toml`](../../pyproject.toml), [`Dockerfile`](../../Dockerfile), [`docker-compose.yml`](../../docker-compose.yml), [`.dockerignore`](../../.dockerignore), [`Makefile`](../../Makefile), [`server.json`](../../server.json), [`run_all_tests.py`](../../run_all_tests.py), [`mkdocs.yml`](../../mkdocs.yml), [`CITATION.cff`](../../CITATION.cff).
- **Responsibility.** Produce the `embeddedos-eosim` distribution, the container image and the MCP registry entry.
- **Public interface.** Distribution `embeddedos-eosim` 3.1.0 with extras `dev`, `viz`, `elf`, `hil`, `api`, `docs`; console script `eosim`; image entry point `eosim`; Make targets `install`, `install-dev`, `install-all`, `test`, `test-unit`, `test-integration`, `coverage`, `lint`, `format`, `check`, `clean`, `build`, `docker`, `docker-push`, `api`, `docs`, `serve-docs`, `version`.
- **Internal structure.** Two-stage `Dockerfile` (`python:3.11-slim` builder and runtime, distribution QEMU packages, non-root user, `eosim doctor` health check).
- **Dependencies.** setuptools, wheel, build, twine; Docker.
- **Tests.** [`tests/unit/test_docker_build.py`](../../tests/unit/test_docker_build.py), [`tests/unit/test_version.py`](../../tests/unit/test_version.py); `build` job in [`ci.yml`](../../.github/workflows/ci.yml).
- **Design home.** EC07 component release (target); EI06 release lane.

### S26 Enterprise deployment templates (`enterprise/`)

- **Path.** [`enterprise/helm/Chart.yaml`](../../enterprise/helm/Chart.yaml), [`enterprise/helm/values.yaml`](../../enterprise/helm/values.yaml), [`enterprise/k8s/deployment.yaml`](../../enterprise/k8s/deployment.yaml), [`enterprise/docker/Dockerfile`](../../enterprise/docker/Dockerfile), [`enterprise/docker/docker-compose.yml`](../../enterprise/docker/docker-compose.yml), [`enterprise/docs/deployment-guide.md`](../../enterprise/docs/deployment-guide.md).
- **Responsibility.** Templates for running the REST API as a service.
- **Public interface.** Helm chart version `3.0.1`; Kubernetes image `ghcr.io/embeddedos-org/eosim:3.0.1`.
- **Internal structure.** No workflow builds or deploys these files (search for `helm`, `k8s` in `.github/workflows/`).
- **Dependencies.** Kubernetes, Helm, Docker.
- **Tests.** None found.
- **Design home.** None. Recorded as a gap below.

### S27 Client shells (`extension/`, `mobile/`, `android/`, `ios/`)

- **Path.** [`extension/`](../../extension/) (Manifest V3 browser extension, version `3.0.1` in [`manifest.json`](../../extension/manifest.json)); [`mobile/`](../../mobile/) (PWA pages and manifest); [`android/`](../../android/) ([`build.gradle.kts`](../../android/app/build.gradle.kts), manifest and resource XML; `versionName = "3.0.1"`; no Kotlin source is tracked); [`ios/`](../../ios/) ([`EoSimAPIClient.swift`](../../ios/EoSim/Sources/API/EoSimAPIClient.swift) and `Info.plist`).
- **Responsibility.** Front ends for a hosted EoSim API under `eosim.io` ([`extension/README.md`](../../extension/README.md), [`android/README.md`](../../android/README.md)).
- **Public interface.** None consumed by other parts of this repository.
- **Internal structure.** Static files; no build or test in any workflow.
- **Dependencies.** Browser, Android SDK 35 (min 26), Swift toolchain.
- **Tests.** None found; [`docs/TEST_REPORT.md`](../TEST_REPORT.md) lists them under "New Features Tested" without a test path.
- **Design home.** None. Recorded as a gap below.

### S28 Documentation collection (`docs/`)

- **Path.** [`docs/`](../) (guides, references, design notes), [`docs/book/`](../book/), [`docs/wiki/`](../wiki/), [`docs/site/`](../site/), [`docs/Doxyfile`](../Doxyfile), [`mkdocs.yml`](../../mkdocs.yml).
- **Responsibility.** User guides (`getting-started`, `cli-reference`, `api-reference`, `rest-api-guide`, `hil-guide`, `docker-guide`, `domain-guide`, `simulator-guide`, `peripheral-guide`, `platform-authoring`, `plugin-development`, `digital-twin-guide`, `analysis-guide`, `production-deployment`); design notes reconciled in [README.md](README.md#repository-local-adrs-and-design-documents); book sources built by [`book-build.yml`](../../.github/workflows/book-build.yml).
- **Public interface.** Rendered site and book; Doxygen output from `ci.yml` job `docs`.
- **Internal structure.** Markdown and assets; this architecture set lives in [`docs/architecture/`](./).
- **Dependencies.** Doxygen, Graphviz; the book toolchain installed by `book-build.yml`.
- **Tests.** `docs` job in [`ci.yml`](../../.github/workflows/ci.yml); `docs-check` job in [`weekly.yml`](../../.github/workflows/weekly.yml).
- **Design home.** Register F12 belongs to eBooks and component docs; EI16 claim-evidence check in `docs.yml`; EI17 for this set.

### S29 Agent process documents and skills

- **Path.** [`.ai/`](../../.ai/) (10 role files), [`AGENTS.md`](../../AGENTS.md), [`CLAUDE.md`](../../CLAUDE.md), [`ORCHESTRATION.md`](../../ORCHESTRATION.md), [`MODES.md`](../../MODES.md), [`HANDOFF.md`](../../HANDOFF.md), [`MEMORY.md`](../../MEMORY.md), [`TASKS.md`](../../TASKS.md), [`QUALITY.md`](../../QUALITY.md), [`TESTING.md`](../../TESTING.md), [`VERIFY.md`](../../VERIFY.md), [`SECURITY-STANDARDS.md`](../../SECURITY-STANDARDS.md); [`skills/eosim-mcp/SKILL.md`](../../skills/eosim-mcp/SKILL.md), [`skills/eosim-flash-debug/SKILL.md`](../../skills/eosim-flash-debug/SKILL.md); [`llms.txt`](../../llms.txt), [`llms-full.txt`](../../llms-full.txt).
- **Responsibility.** Working rules for coding agents (generated scaffold, marked `eos-ai-scaffold`) and task-level skills for MCP use and flash debugging.
- **Public interface.** Documents only.
- **Internal structure.** [`VERIFY.md`](../../VERIFY.md) defines states `PASS`, `FAIL`, `NOT RUN`, `UNKNOWN`; ADR-208 uses pass, fail, blocked, not run, unsupported and cancelled (see [ERROR-HANDLING.md](ERROR-HANDLING.md#pass-fail-and-not-run)).
- **Dependencies.** None.
- **Tests.** None.
- **Design home.** ADR-205 (agents draft, do not sign), EI14 for agent containment; the scaffold is shared organisation material.

### S30 Examples (`examples/`)

- **Path.** [`examples/README.md`](../../examples/README.md), [`examples/cluster-demo/cluster.yml`](../../examples/cluster-demo/cluster.yml), [`examples/cluster-demo/automotive.yml`](../../examples/cluster-demo/automotive.yml).
- **Responsibility.** Sample cluster definitions for `Cluster.from_yaml` ([S02](#s02-core-model-eosimcore)).
- **Public interface.** YAML files.
- **Internal structure.** Nodes reference platform names and roles; links name a type and endpoints. No CLI command runs a cluster ([`README.md`](../../README.md)).
- **Dependencies.** [S02](#s02-core-model-eosimcore).
- **Tests.** None found.
- **Design home.** Not applicable.

### S31 Promotional media (`promo/`)

- **Path.** [`promo/promo_scene.py`](../../promo/promo_scene.py), [`promo/generate_audio.py`](../../promo/generate_audio.py).
- **Responsibility.** Generate the promotional video built by [`video-build.yml`](../../.github/workflows/video-build.yml).
- **Public interface.** Scripts run by the workflow.
- **Internal structure.** Standalone scripts.
- **Dependencies.** Packages installed in `video-build.yml`.
- **Tests.** None.
- **Design home.** Not applicable; ADR-208 rule 7 (large media not committed) applies to its outputs.

### S32 Committed generated outputs

- **Path.** [`coverage.json`](../../coverage.json) (about 850 KB), [`out/logs/stm32f4.log`](../../out/logs/stm32f4.log).
- **Responsibility.** None; generated files tracked in Git.
- **Public interface.** None.
- **Internal structure.** Coverage data and one run log.
- **Dependencies.** None.
- **Tests.** None.
- **Design home.** ADR-208 rule 7 and EI18 (evidence store); tracked in [EoSim#193](https://github.com/embeddedos-org/EoSim/issues/193).

## Public interfaces

The adoption map asks this set to record the MCP, REST and HIL surfaces (EB:B11 acceptance criterion 4).

### CLI

Entry point `eosim` ([`pyproject.toml`](../../pyproject.toml) `[project.scripts]`); also `python -m eosim` ([`eosim/__main__.py`](../../eosim/__main__.py)). Reference: [`docs/cli-reference.md`](../cli-reference.md).

| Command | Options that change evidence | Implementation |
| --- | --- | --- |
| `eosim run <platform>` | `--firmware`, `--timeout` (default 60), `--dry-run` (QEMU only; refused on other engines), `--expect TEXT` (QEMU), `--log-dir` (default `out/logs`) | `run`, `_run_qemu`, `_run_renode`, `_run_eosim` in [`eosim/cli/main.py`](../../eosim/cli/main.py) |
| `eosim simulate --platform P` | `--duration` (default 60), `--nested-install` (prints a message only) | `simulate` → the same launchers as `run` |
| `eosim test <platform>` | `--timeout`; `--junit/--no-junit` is accepted | `test` → `get_engine(plat).run()` → `run_checks()` |
| `eosim validate [config] [--all]` | — | `validate` → [`eosim/core/schema.py`](../../eosim/core/schema.py) |
| `eosim artifact <platform>` | `--output` | `artifact` (writes a manifest file) |
| `eosim doctor` | — | `doctor` → [`eosim/core/host.py`](../../eosim/core/host.py) |
| `eosim hil detect\|connect\|flash\|monitor` | `--adapter` (default `stlink`), `--target` (default `stm32f4`), `--serial`, `--gdb-port` | `hil_*` → [`eosim/integrations/openocd.py`](../../eosim/integrations/openocd.py) |
| `eosim eos find\|build\|test\|test-suite`, `eosim ecosystem` | `--source`, `--workspace`, `--only`, `--simulate/--no-simulate` | [`eosim/integrations/eos_runner.py`](../../eosim/integrations/eos_runner.py), [`eosim/integrations/ecosystem.py`](../../eosim/integrations/ecosystem.py) |
| `eosim simulator run <product>` | `--ticks` (default 100), `--scenario` | `simulator_run` → `SimulatorFactory` |
| `eosim list\|list-platforms\|search\|info\|stats`, `domain`, `modeling`, `simulator list\|products`, `bridge`, `gui`, `api` | — | [`eosim/cli/main.py`](../../eosim/cli/main.py) |

### MCP server (stdio)

Started with `python -m eosim.mcp` ([`eosim/mcp/__main__.py`](../../eosim/mcp/__main__.py)); described for the MCP Registry by [`server.json`](../../server.json). Protocol revision `2026-07-28`, server name `eosim-mcp`, server version `0.1.0` ([`eosim/mcp/server.py`](../../eosim/mcp/server.py)). Methods: `server/discover`, `tools/list`, `tools/call`, `ping`; `initialize` is rejected with -32601. Conformance notes: [`docs/mcp-conformance-2026-07-28.md`](../mcp-conformance-2026-07-28.md).

| Tool | Behaviour (from the `TOOLS` table and tool functions in [`eosim/mcp/tools.py`](../../eosim/mcp/tools.py)) |
| --- | --- |
| `list_platforms` | Registry listing with filters |
| `sim_launch` | Dry-run by default (returns the launch plan); with `dry_run: false` spawns `python -m eosim run` detached and writes a session record |
| `sim_build` | Dry-run by default; otherwise builds an EoS tree and returns a bounded log tail |
| `sim_flash` | Dry-run by default; otherwise copies the image to `out/firmware/<platform>/` with a `.meta.json` sidecar (sha256, size, staged_at); no device is programmed |
| `sim_status` | Session state from the session record and process liveness |
| `console_tail` | Tail of a session log |
| `gpio_poke` | Dry-run by default; appends a GPIO event to the session's `.gpio.jsonl` control file; no module in `eosim/` reads that file at 03c8820 |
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

`eosim hil` commands and the `HILSession` class drive real targets through OpenOCD and a serial port ([S12](#s12-hil-adapters-eosimintegrations)). Guide: [`docs/hil-guide.md`](../hil-guide.md). `eosim hil flash` is one of the three programming paths named by EI21 (with eBoot `tools/eflash.py` and `ebuild flash`).

### Python library

Importable entry points used across components: `Platform`, `discover_platforms`, `PlatformRegistry`, `validate_platform` ([`eosim/core/__init__.py`](../../eosim/core/__init__.py)); `get_engine`, `SimResult` ([`eosim/engine/backend.py`](../../eosim/engine/backend.py)); `run_checks` ([`eosim/tests/runner.py`](../../eosim/tests/runner.py)); `VirtualMachine` ([`eosim/engine/native/__init__.py`](../../eosim/engine/native/__init__.py)); `SimulatorFactory` ([`eosim/engine/native/simulators/__init__.py`](../../eosim/engine/native/simulators/__init__.py)). The package ships `py.typed` ([`eosim/py.typed`](../../eosim/py.typed)).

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
  mcp -- "sim_build" --> eco
  cli --> reg --> data
  cli --> backend
  cli -- "eosim run (direct launchers)" --> native
  backend --> native
  backend --> qclients
  native --> sims
  cli --> checks --> backend
  cli --> hil
  hil --> qclients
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
| New engine | Add an engine class with `available()` and `run()` returning `SimResult`, and a branch in `get_engine()`; add the name to `VALID_ENGINES` | [`eosim/engine/backend.py`](../../eosim/engine/backend.py), [`eosim/core/schema.py`](../../eosim/core/schema.py), [`docs/engine-integration.md`](../engine-integration.md) |
| Plugins | Subclass `PluginBase`; `PluginLoader` imports `.py` files from configured directories. No CLI command or server constructs a `PluginLoader` at 03c8820 | [`eosim/plugins/base.py`](../../eosim/plugins/base.py), [`eosim/plugins/loader.py`](../../eosim/plugins/loader.py), [`docs/plugin-development.md`](../plugin-development.md) |
| MCP tool | Add an entry to `TOOLS` with an `inputSchema` | [`eosim/mcp/tools.py`](../../eosim/mcp/tools.py) |
| Translations | Add a locale JSON file and its code to `_SUPPORTED` | [`eosim/i18n/locales/`](../../eosim/i18n/locales/), [`eosim/i18n/translator.py`](../../eosim/i18n/translator.py) |
| Agent skills | Skill documents for MCP use and flash debugging | [`skills/eosim-mcp/SKILL.md`](../../skills/eosim-mcp/SKILL.md), [`skills/eosim-flash-debug/SKILL.md`](../../skills/eosim-flash-debug/SKILL.md) |

## Current state

- The surfaces the design names (MCP server with 8 tools, REST API, `hil flash`) exist at the paths above. The WebSocket endpoint is defined but not registered, and the REST simulation routes have no creation path (see [Public interfaces](#public-interfaces)).
- Two run paths exist: CLI launchers (`eosim run`, `eosim simulate`) and engine classes (`eosim test`, `collect_artifacts`). Their result semantics differ (see [ERROR-HANDLING.md](ERROR-HANDLING.md)).
- `eosim test` accepts `--junit/--no-junit`, but the function body does not use the flag ([`eosim/cli/main.py`](../../eosim/cli/main.py), `test`); the README says the command "can write JUnit XML" ([`README.md`](../../README.md)). Not verified.
- Fault injection: a search for fault-injection code finds it in the BCI simulator ([`eosim/engine/native/simulators/bci.py`](../../eosim/engine/native/simulators/bci.py)) and as a catalog entry in [`eosim/core/modeling.py`](../../eosim/core/modeling.py); no general fault-injection component exists.
- The analysis modules carry standard names in their docstrings: [`eosim/analysis/safety.py`](../../eosim/analysis/safety.py) ("ISO 26262, IEC 61508") and [`eosim/analysis/security.py`](../../eosim/analysis/security.py) ("ISO 21434, IEC 62443"); [`docs/analysis-guide.md`](../analysis-guide.md) has a "Functional Safety (ISO 26262 / IEC 61508)" section. This is the claim EOSIM-04 names.
- Of the 32 subsystems, the design places 23 (Simulation/HIL cluster, register entries, contracts or backlog items), 3 are not applicable to it (S20, S30, S31), and 6 have no home in the design: the EoS and ecosystem runners (S14), the GUI as distinct from EoStudio (S16), code generation (S18), environment configuration (S22), the enterprise templates (S26) and the client shells (S27). The [README coverage table](README.md#subsystem-coverage) lists each.

## Target state (v10.2.1)

- Components align with the target responsibility in `architecture.md` §2 and the logical map in §14: backend capabilities, fixtures, run receipts, fault and HIL.
- A receipt component produces EC06 receipts from every run path, with the fields ADR-208 rule 2 lists (EB:B11, EI04).
- A capability component reports EC02 target capability records per platform and engine (EB:B11 "capability negotiation").
- Fault injection is available beyond one simulator and recorded in receipts (EB:B11, end-to-end flow stage 5).
- One device-programming owner is chosen among eBoot `eflash.py`, `ebuild flash` and `eosim hil flash`; the others become thin wrappers (EI21, ADR-205 consequence "HIL programming via the single owner").
- The HIL subsystem acts as the "hardware test runner" of the hardware reference: pinned board, bitstream and image, instrument readings and an evidence receipt, with no direct field command authority (register F08, L11, HW30).
- Peripheral register models and descriptors are derived from EC04 hardware/software interface records and carry board IDs (ADR-206, EI34).
- Analysis modules make no compliance or certification claim without scope and an independent process; otherwise "not assessed" (ADR-208 rule 6, EI16, EOSIM-04). Power and performance figures are measured on a board before they are reported as profiles (register L05, E07).
- MCP tools, as agent tools in zone Z3, meet the Z3 admission criteria (EI14, `architecture.md` §5.3) before a profile includes them.

## Gaps

| Gap | Evidence | Design reference | Tracked by |
| --- | --- | --- | --- |
| Analysis modules and guide label list trackers with ISO 26262, IEC 61508, ISO 21434 and IEC 62443 | [`eosim/analysis/safety.py`](../../eosim/analysis/safety.py), [`eosim/analysis/security.py`](../../eosim/analysis/security.py), [`docs/analysis-guide.md`](../analysis-guide.md) | EOSIM-04, ADR-208 rule 6 | EI16 ([.github#57](https://github.com/embeddedos-org/.github/issues/57)) |
| The design says EoSim ships a REST/WebSocket API, but the WebSocket handler is not registered and no route or caller outside tests creates a simulation | [`eosim/api/websocket.py`](../../eosim/api/websocket.py), [`eosim/api/server.py`](../../eosim/api/server.py) (`add_simulation`), [`eosim/api/routes.py`](../../eosim/api/routes.py), [`docs/rest-api-guide.md`](../rest-api-guide.md) | `architecture.md` §2 EoSim row; EB:B11 criterion 4 | [EoSim#193](https://github.com/embeddedos-org/EoSim/issues/193) |
| No organisation contract covers EoSim's MCP tool surface, REST API or HIL commands; consumers have no versioned interface record in the contract index | [`eosim/mcp/tools.py`](../../eosim/mcp/tools.py), [`eosim/api/routes.py`](../../eosim/api/routes.py); contract index has no such row | ADR-203 (one contract index); EB:B11 criterion 4 | EI29 ([embeddedos-stack#71](https://github.com/embeddedos-org/embeddedos-stack/issues/71)); [EoSim#193](https://github.com/embeddedos-org/EoSim/issues/193) |
| `eosim test --junit` is accepted and documented but writes no JUnit XML | [`eosim/cli/main.py`](../../eosim/cli/main.py) (`test`), [`README.md`](../../README.md) | ADR-208 rule 6 (claims follow evidence) | [EoSim#193](https://github.com/embeddedos-org/EoSim/issues/193) |
| Fault injection exists only in the BCI simulator | [`eosim/engine/native/simulators/bci.py`](../../eosim/engine/native/simulators/bci.py) | EB:B11; end-to-end flow stage 5 | EB:B11 ([EoSim#190](https://github.com/embeddedos-org/EoSim/issues/190)) |
| No single device-programming owner; `eosim hil flash` is one of three paths | [`eosim/cli/main.py`](../../eosim/cli/main.py) (`hil_flash`), [`eosim/integrations/openocd.py`](../../eosim/integrations/openocd.py) | EI21, ADR-205 | EI21 ([eOffice#140](https://github.com/embeddedos-org/eOffice/issues/140)) |
| Renode descriptors cannot boot from the repository: two of the four name no `.resc` or `.repl` file and the two that do name files that are not tracked, although `pyproject.toml` packages `**/*.resc` and `**/*.repl` | [`eosim/platforms/arm-mcu/platform.yml`](../../eosim/platforms/arm-mcu/platform.yml), [`eosim/platforms/arm64/platform.yml`](../../eosim/platforms/arm64/platform.yml), [`eosim/platforms/raspi4/platform.yml`](../../eosim/platforms/raspi4/platform.yml), [`eosim/platforms/riscv64/platform.yml`](../../eosim/platforms/riscv64/platform.yml); `git ls-files` shows no `.resc` or `.repl`; [`pyproject.toml`](../../pyproject.toml) | EI22 ("real QEMU or Renode boot job"); EB:B11 ("real virtual boot") | tracked in [EoSim#193](https://github.com/embeddedos-org/EoSim/issues/193) |
| `gpio_poke` reports a queued GPIO change "for the simulator to consume", but no component in `eosim/` reads the control file | [`eosim/mcp/tools.py`](../../eosim/mcp/tools.py) (`gpio_poke`, `TOOLS` description); search for `gpio.jsonl` in `eosim/`; [`README.md`](../../README.md) MCP table | ADR-208 rule 6; EI04 (audit of success-reporting sites) | tracked in [EoSim#193](https://github.com/embeddedos-org/EoSim/issues/193) |
| The EoS and ecosystem runners build and test other organisation repositories, but the design gives this role to no repository and EI21 records only ebuild's overlapping functions | [`eosim/integrations/ecosystem.py`](../../eosim/integrations/ecosystem.py), [`eosim/integrations/eos_runner.py`](../../eosim/integrations/eos_runner.py); backlog EI21 criteria | ADR-201 (EP4 build owned by ebuild), ADR-203 (composition owned by embeddedos-stack), EI21 | tracked in [EoSim#193](https://github.com/embeddedos-org/EoSim/issues/193) |
| Register entries that name EoSim as co-owner are implemented only as models or not at all: L05 power and E07 performance (helpers compute from declared figures), I13 and S2-63 digital twin (no measured input), L06 diagnostics (register and memory reads only) | [`eosim/analysis/power.py`](../../eosim/analysis/power.py), [`eosim/analysis/timing.py`](../../eosim/analysis/timing.py), [`eosim/digital_twin/twin.py`](../../eosim/digital_twin/twin.py), [`eosim/integrations/hil_session.py`](../../eosim/integrations/hil_session.py) | Capability register E07, L05, L06, I13, S2-63 | tracked in [EoSim#193](https://github.com/embeddedos-org/EoSim/issues/193) (see [README.md](README.md#gaps)) |
