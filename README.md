# EoSim — Embedded Simulation and Test Platform for EoS

<!-- begin: org-uniform badges (audit-2026-05) -->
[![CI](https://github.com/embeddedos-org/EoSim/actions/workflows/ci.yml/badge.svg)](https://github.com/embeddedos-org/EoSim/actions/workflows/ci.yml)
[![CodeQL](https://github.com/embeddedos-org/EoSim/actions/workflows/codeql.yml/badge.svg)](https://github.com/embeddedos-org/EoSim/actions/workflows/codeql.yml)
[![OpenSSF Scorecard](https://api.securityscorecards.dev/projects/github.com/embeddedos-org/EoSim/badge)](https://securityscorecards.dev/viewer/?uri=github.com/embeddedos-org/EoSim)
[![Release](https://img.shields.io/github/v/tag/embeddedos-org/EoSim?label=release&sort=semver)](https://github.com/embeddedos-org/EoSim/releases)
[![License](https://img.shields.io/github/license/embeddedos-org/EoSim)](LICENSE)
<!-- end: org-uniform badges (audit-2026-05) -->
[![Scheduled](https://github.com/embeddedos-org/EoSim/actions/workflows/scheduled.yml/badge.svg)](https://github.com/embeddedos-org/EoSim/actions/workflows/scheduled.yml)

EoSim is a Python toolkit for simulating and testing embedded targets before (or
alongside) real hardware. It provides a YAML platform registry, a command-line
tool, a small built-in ("native") simulation engine, launchers for QEMU and
Renode, Python domain simulators (vehicle, drone, medical, industrial and
others), an optional Tkinter GUI, hardware-in-the-loop helpers built on OpenOCD,
and a stdio MCP server so AI coding agents can drive simulations.

## Status

**Beta** (`Development Status :: 4 - Beta` in `pyproject.toml`). The package
version in this tree is `3.1.0`; the latest tagged release is `v3.0.2` (see
[CHANGELOG.md](CHANGELOG.md), which has an `[Unreleased]` section).

Be clear about what each part does:

| Part | Maturity | Notes |
|---|---|---|
| Platform registry, CLI, config validation | Working | 161 platform definitions; `eosim validate --all` validates all of them |
| QEMU launcher (10 platforms) | Working, needs QEMU installed | `--dry-run` prints the QEMU command; `--expect TEXT` makes the run pass only if the guest prints TEXT |
| Renode launcher (4 platforms) | Not usable as shipped | Needs Renode and a `.resc` script. No script is in the repository, so the four platforms run on Renode only after you add one and name it in `resc:`. `eosim doctor` reports whether Renode is found |
| Native engine (147 platforms) | **Experimental, limited** | A behavioural model, not a full instruction-set emulator. The CPU model decodes only a handful of 32-bit ARM instructions and halts on anything it does not decode. Without `--firmware`, `eosim run` refuses to report success |
| Domain simulators (53 types, 79 product templates) | Working Python models | Behavioural models for testing control logic, not physics-accurate or certified models |
| GUI, REST API, HIL, external-tool bridges | Optional | Need extra packages or external tools (Tkinter, FastAPI, OpenOCD, Gazebo, X-Plane, OpenFOAM, ...) |
| MCP server | Working | 8 tools over stdio; launch/build/flash tools are dry-run by default |

Simulation results are simulation results. Nothing in this repository is a
substitute for testing on real hardware, and nothing here is certified.

## Where it fits in EoS

EoSim is development and CI tooling. The EoS organisation lists it with
EoStudio and ePhysicalAI-PCB-Hardware-Designs under engineering and hardware tools. Its
role is simulation, emulation and HIL coordination for EoS targets, with results
labelled as simulated rather than hardware-verified.

## What it does

- **Platform registry** — 161 YAML platform definitions under
  [`eosim/platforms/`](eosim/platforms/), covering 16 architectures (arm, arm64,
  riscv32, riscv64, x86_64, xtensa, mips, mipsel, powerpc, tricore, avr, msp430,
  pic, rx, arc, microblaze). Filter by arch, vendor, class, engine or domain;
  output as table, JSON or CSV.
- **Engines** — `eosim` (native, 147 platforms), `qemu` (10), `renode` (4).
  The backend also has bridge classes for X-Plane, Gazebo, OpenFOAM, CARLA,
  AirSim and ROS 2; these only work when the external tool is installed.
- **Validation tests** — `eosim test <platform>` runs the checks in a
  platform's `tests.yml` and can write JUnit XML.
- **Domain simulators** — 53 simulator types (vehicle, drone, robot, medical,
  nuclear, traffic, satellite, weather, finance, ...) and 79 product templates,
  runnable with `eosim simulator run <product> --ticks N --scenario NAME`.
- **GUI** (optional, Tkinter) — GPIO, UART terminal, CPU state, memory view,
  peripheral registers, a build panel, and 32 domain renderers under
  [`eosim/gui/renderers/`](eosim/gui/renderers/).
- **Hardware-in-the-loop** — `eosim hil detect|connect|flash|monitor`, using
  OpenOCD and a serial bridge (needs the `hil` extra and real hardware).
- **QEMU tooling** — QMP client, GDB remote client, ELF loader
  ([`eosim/engine/qemu/`](eosim/engine/qemu/)).
- **Analysis, digital twin, codegen, plugins, i18n** — Python modules under
  `eosim/analysis/`, `eosim/digital_twin/`, `eosim/codegen/`, `eosim/plugins/`,
  and `eosim/i18n/` (10 locale files).
- **Cluster definitions** — [`eosim/core/cluster.py`](eosim/core/cluster.py)
  loads a multi-node cluster YAML and validates its node and platform names; it
  does not run the nodes, and the CLI has no cluster command. Example files are
  in [`examples/cluster-demo/`](examples/cluster-demo/).
- **Ecosystem runner** — `eosim ecosystem` builds and tests every EoS
  repository found in a workspace (see below).
- **REST API** — `eosim api` (needs the `api` extra: FastAPI + Uvicorn).
- **MCP server** — `python -m eosim.mcp` (see below).

## Install

Requires Python 3.9 or newer. Core dependencies are only `click` and `pyyaml`.

```bash
pip install git+https://github.com/embeddedos-org/EoSim.git
```

From a clone, with test and lint tools:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"      # pytest, pytest-cov, ruff
# other extras: viz, elf, hil, api, docs, all
```

## Quick start

```bash
eosim doctor                      # check Python packages, engines, registry
eosim list                        # all platforms
eosim list --engine qemu          # filter by arch / vendor / class / engine / domain
eosim search nrf                  # search by name, vendor, SoC or architecture
eosim info stm32f4                # show a platform definition
eosim stats                       # registry statistics
eosim validate --all              # validate every platform config
eosim run x86_64-linux --dry-run  # print the QEMU command without running it
eosim run stm32f4 --firmware build/app.bin
eosim test stm32f4 --junit
eosim simulator run vehicle --ticks 5
eosim gui stm32f4                 # optional Tkinter UI
```

What to expect:

- `eosim run <native-platform>` without `--firmware` prints
  `NO FIRMWARE - nothing was executed` and exits with status 2. This is
  deliberate, so a run that executed nothing is never reported as a pass.
- `eosim test <platform>` without firmware fails its `boot_success` check and
  exits 1.
- QEMU platforms need the matching `qemu-system-*` binary. `esp32-qemu` needs
  Espressif's QEMU fork; EoSim looks for it on `PATH`, then under
  `$IDF_TOOLS_PATH` (default `~/.espressif`)`/tools/qemu-*/*/qemu/bin`, where
  `idf_tools.py install qemu-xtensa` puts it.

## Platforms

`eosim list` is the authoritative list. Summary of the registry in this tree
(from `eosim stats`):

| Class | Count | | Arch | Count |
|---|---|---|---|---|
| mcu | 62 | | arm | 62 |
| sbc | 21 | | arm64 | 52 |
| virtual | 12 | | x86_64 | 8 |
| automotive | 11 | | riscv32 | 8 |
| fpga | 8 | | riscv64 | 8 |
| soc | 7 | | xtensa | 6 |
| ai-accelerator | 6 | | mipsel | 3 |
| desktop | 6 | | avr | 3 |
| tv | 6 | | mips, tricore, rx | 2 each |
| other (mobile, devboard, safety, router, ...; 3 have no class set) | 22 | | powerpc, msp430, pic, microblaze, arc | 1 each |

Platforms that use an external engine:

| Platform | Engine | Description |
|---|---|---|
| `x86_64-linux` | qemu | x86_64 generic Linux (q35) |
| `mipsel-linux` | qemu | MIPS Malta Linux |
| `arm-vexpress` | qemu | ARM Versatile Express A15 |
| `imx8m` | qemu | NXP i.MX 8M (Cortex-A53 + M4) |
| `jetson-orin` | qemu | NVIDIA Jetson Orin (Cortex-A78AE) |
| `jetson-agx-orin` | qemu | NVIDIA Jetson AGX Orin Developer Kit |
| `arduino-ventuno-q` | qemu | Arduino VENTUNO Q |
| `debix-m8391-01` | qemu | DEBIX M8391-01 (MediaTek Genio 720) |
| `bluemag-pi` | qemu | Upbeat Bluemag Pi (RISC-V) |
| `esp32-qemu` | qemu | ESP32 on Espressif's QEMU; boots a flash image (`--firmware img.flash.bin --expect TEXT`) |
| `arm64-linux` | renode | ARM64 generic Linux |
| `riscv64-linux` | renode | RISC-V 64 Linux |
| `raspi4` | renode | Raspberry Pi 4 (BCM2711) |
| `arm-mcu` | renode | ARM Cortex-M MCU (STM32F4) |

All other platforms (for example `stm32f4`, `stm32h7`, `nrf52`, `nrf5340`,
`rp2040`, `esp32`, `esp32c3`, `sifive_u`, `aurix-tc3xx`, `s32k344`,
`raspi5`, `beaglebone`, and the `*-sim` domain platforms) use the native engine,
with the limits described under [Status](#status).

### Platform definition format

Each platform is a directory under `eosim/platforms/` with a `platform.yml`
(46 of the 161 also have a `tests.yml`). Example, abridged from
[`eosim/platforms/arm64/platform.yml`](eosim/platforms/arm64/platform.yml):

```yaml
name: arm64-linux
display_name: ARM64 Generic Linux
arch: arm64
engine: renode
class: virtual
vendor: ARM
repl: arm64/generic_linux.repl
resc: arm64/generic_linux.resc
qemu:
  machine: virt
  cpu: cortex-a57
boot:
  kernel: images/arm64-Image
  rootfs: images/arm64-rootfs.ext4
runtime:
  memory_mb: 2048
  headless: true
  uart: sysbus.uart0
```

See [docs/platform-authoring.md](docs/platform-authoring.md) for the full format.

## CLI commands

| Command | Description |
|---|---|
| `eosim list` / `list-platforms` | List platforms (filters: `--arch`, `--vendor`, `--class`, `--engine`, `--domain`; `--group-by`; `--format table\|json\|csv`) |
| `eosim info <platform>` | Show a platform definition |
| `eosim search <query>` | Search by name, vendor, SoC or architecture |
| `eosim stats` | Registry statistics |
| `eosim validate [config] [--all]` | Validate platform config files |
| `eosim run <platform>` / `simulate` | Run a simulation (`--firmware`, `--timeout`, `--dry-run`, `--expect`, `--log-dir`) |
| `eosim test <platform>` | Run a platform's validation checks (`--junit`) |
| `eosim artifact <platform>` | Export simulation artifacts |
| `eosim doctor` | Check the environment |
| `eosim simulator list\|products\|run` | Domain simulators and product templates |
| `eosim domain list\|info` | Simulation domain profiles |
| `eosim modeling` | Simulation modelling methods and parameters |
| `eosim gui [platform]` | Launch the Tkinter UI |
| `eosim hil detect\|connect\|flash\|monitor` | Hardware-in-the-loop via OpenOCD |
| `eosim bridge xplane\|gazebo\|openfoam\|status` | External tool bridges |
| `eosim eos build\|find\|test\|test-suite` | Build and test an EoS source tree |
| `eosim ecosystem` | Build and test every EoS repo in a workspace |
| `eosim api` | Start the REST API server |

Full reference: [docs/cli-reference.md](docs/cli-reference.md).

## MCP server

EoSim exposes a [Model Context Protocol](https://modelcontextprotocol.io/) server
(spec rev 2026-07-28) so AI coding agents can list platforms, launch simulations
and check results against the simulator instead of guessing. It speaks
newline-delimited JSON-RPC 2.0 over stdio and needs nothing beyond EoSim's own
dependencies. It is stdio-only; there is no remote endpoint.

```bash
python -m eosim.mcp
```

| Tool | Description |
|---|---|
| `list_platforms` | List simulation platforms; filters: `arch`, `vendor`, `engine`, `domain`, `limit` |
| `sim_launch` | Launch a simulation; `platform` (required), `headless`, `timeout`, `firmware`. Dry-run by default — set `dry_run: false` to actually start the simulator detached |
| `sim_build` | Build EoS from source; `source` (optional, resolved via `EOS_SOURCE` / `./eos`). Dry-run by default — set `dry_run: false` to run the build and get a bounded log tail |
| `sim_flash` | Stage a firmware image into a platform's simulated flash; `platform` and `firmware` (required). Dry-run by default — set `dry_run: false` to copy it to `out/firmware/<platform>/` with a `.meta.json` sidecar |
| `console_tail` | Return the tail of a running session's console log; `session_id` (required, from `sim_launch` with `dry_run: false`), `lines` (default 50), `log_dir` (default `out/logs`) |
| `sim_status` | Report a session's state (running/exited, from the persisted session record and pid liveness), pid, platform, uptime, log size; `session_id` (required), `log_dir` (default `out/logs`) |
| `gpio_poke` | Queue a GPIO pin change for a running session by appending one event to the session's `<platform>-<session_id>.gpio.jsonl` control file; `session_id`, `pin` (0-255), `value` (0/1) required. Dry-run by default; fails closed for exited or unknown sessions |
| `net_capture` | Summarize a recorded pcap for a session (offline only: packet count, protocol histogram, top talkers, bounded packet summaries; no payloads); `session_id` (required), `pcap_path`, `max_packets` (default 200), `log_dir` |

Planned: `i2c_poke`, `spi_poke` (tracked in issue #37).

Implemented methods are `server/discover`, `tools/list`, `tools/call` and
`ping`. There is no `initialize` handshake; every request with an `id` must carry `_meta`
with `io.modelcontextprotocol/protocolVersion` and
`io.modelcontextprotocol/clientCapabilities`. Tool arguments are validated
against each tool's `inputSchema`. See
[docs/mcp-conformance-2026-07-28.md](docs/mcp-conformance-2026-07-28.md).

Registry metadata: [`server.json`](server.json) describes the server for the MCP
Registry (name `io.github.embeddedos-org/eosim`, version matching
`pyproject.toml`). The `server-json` job in the CI workflow
([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) checks it on every
change to either file.

### Connecting a client

Point the client at the Python interpreter EoSim is installed in, not a bare
`python`, which may resolve to one without it. This `mcpServers` entry is the
shape Claude Desktop (`claude_desktop_config.json`) and other stdio MCP clients
read:

```json
{
  "mcpServers": {
    "eosim": {
      "command": "/path/to/venv/bin/python",
      "args": ["-m", "eosim.mcp"]
    }
  }
}
```

Claude Code:

```bash
claude mcp add eosim -- /path/to/venv/bin/python -m eosim.mcp
```

## Testing the whole organisation

`eosim ecosystem` (Python: `eosim.integrations.ecosystem`) builds and tests every
repository in a workspace, so one command covers the platform rather than each
repo separately. Use `--list` to see what would be tested and how, and
`--only <repo>` to restrict the run.

```python
from eosim.integrations.ecosystem import find_repos, test_repo_all

for name, path in sorted(find_repos("/path/to/workspace").items()):
    for result in test_repo_all(name, path):
        print(result.repo, result.kind, result.status,
              result.tests_passed, result.tests_failed)
```

Repositories are found by inspecting the workspace, not from a hardcoded list,
and each one's build systems are detected from the files it contains, including
below the root (so a repo whose firmware lives in `firmware/build-system/` is
built rather than skipped). A repo with more than one build system is exercised
through all of them. Repository names are matched case-sensitively, exactly as
they are on disk.

| Status | Meaning |
|---|---|
| `PASS` | Built and its tests passed |
| `FAIL` | Built and its tests failed, or the repo's own build is broken |
| `DEPS` | The suite would run, but a dependency is missing from this environment — an unset `*_SDK_PATH`, a failed `find_package`, an uninstalled Python module |
| `SKIP` | Not tested here: nothing to test, or a required tool is missing (for example `npm` not installed or `npm ci` not run) |
| `ERROR` | The runner itself could not complete |

`DEPS` is kept separate from `FAIL` because "install the nRF5 SDK" and "this
CMakeLists references a missing source file" need different fixes. Test counts
are whatever the underlying runner printed; they are never inferred from an exit
status. A sweep in which some repos were skipped is reported as `INCOMPLETE`,
not `PASSED`.

## Development

```bash
make test            # unit tests (pytest tests/unit/)
make test-integration
make coverage        # coverage gate: fail_under = 70 (pyproject.toml)
make lint            # ruff check eosim/
python -m pytest tests -q
```

The test suite lives in [`tests/`](tests/) (`unit/`, `integration/`,
`functional/`, `performance/`, `simulation/`, `scenarios/`). Most tests need only
the core dependencies plus pytest; a few are skipped when optional packages are
absent.

## Repository layout

```
EoSim/
├── eosim/
│   ├── cli/            Click CLI (entry point: eosim.cli.main:cli)
│   ├── core/           Platform model, registry, schema, cluster, jobs, domains
│   ├── engine/         Engine backends (native, QEMU, Renode, external bridges)
│   │   ├── native/     Native engine: CPU/memory/bus models, peripherals, 53 domain simulators
│   │   └── qemu/       QMP client, GDB client, ELF loader, state bridge
│   ├── platforms/      161 platform definitions (platform.yml, tests.yml)
│   ├── gui/            Tkinter UI, widgets, domain renderers
│   ├── integrations/   HIL, serial bridge, OpenOCD, ROS 2, Gazebo, CARLA, ecosystem runner, ...
│   ├── mcp/            MCP stdio server and tools
│   ├── api/            REST API (FastAPI)
│   ├── analysis/       Power, thermal, timing, safety and security analysis helpers
│   └── ...             artifacts, codegen, config, digital_twin, i18n, network, plugins, tests
├── tests/              pytest suites
├── examples/           Cluster definition examples
├── docs/               Guides, API/CLI reference, book source, wiki pages, product page
├── Dockerfile, docker-compose.yml
├── Makefile
└── pyproject.toml
```

## Documentation

- [Getting started](docs/getting-started.md)
- [Architecture](docs/architecture.md)
- [CLI reference](docs/cli-reference.md) and [API reference](docs/api-reference.md)
- [Platform authoring](docs/platform-authoring.md)
- [Simulator guide](docs/simulator-guide.md), [Domain guide](docs/domain-guide.md),
  [Peripheral guide](docs/peripheral-guide.md)
- [Engine integration](docs/engine-integration.md),
  [Plugin development](docs/plugin-development.md)
- [HIL guide](docs/hil-guide.md), [REST API guide](docs/rest-api-guide.md),
  [Docker guide](docs/docker-guide.md)
- [Digital twin guide](docs/digital-twin-guide.md),
  [Analysis guide](docs/analysis-guide.md)
- [MCP conformance notes](docs/mcp-conformance-2026-07-28.md)
- [BCI harness specification](docs/bci-harness-spec.md) (simulated BIO1 harness: specification and implementation notes)
- [CHANGELOG.md](CHANGELOG.md)

## Security notes

### QEMU QMP

The QMP client connects to QEMU over TCP or Unix sockets. **QMP has no built-in
authentication.**

- Bind QMP to localhost (`-qmp tcp:127.0.0.1:4444,server,wait=off`); never
  expose it on `0.0.0.0` or a public interface.
- For remote access use an SSH tunnel or VPN.
- `QMPClient.connect_tcp()` logs a warning when connecting to a non-localhost host.
- Prefer Unix domain sockets (`-qmp unix:/tmp/qmp.sock,server,wait=off`) for
  isolation through filesystem permissions.

### Serial input

`SerialBridge` strips control characters (except `\t`, `\n`, `\r`) from data
read from physical serial ports and limits each line to 4096 bytes before
forwarding it to the simulated UART. Never pass bridged serial data to a shell.

### Docker

The [`Dockerfile`](Dockerfile) is a two-stage build on `python:3.11-slim` that
installs the wheel plus `qemu-system-{arm,aarch64,riscv64,x86,mips}`, runs as
the non-root `eosim` user (UID 1000), uses `eosim doctor` as its `HEALTHCHECK`,
and exposes no ports.

### CI checks

| Workflow | Trigger | What it runs |
|---|---|---|
| [CI](.github/workflows/ci.yml) | Push, PR | Ruff lint/format, unit tests on Linux/Windows/macOS with Python 3.11-3.13, coverage, platform validation, simulator smoke tests, docs build, package build; on PRs also quick checks and a coverage gate; `server.json` validation; workflow allowlist guard |
| [PR policy](.github/workflows/pr-policy.yml) | PR | Linked-issue check, assign the PR to its author |
| [CodeQL](.github/workflows/codeql.yml) | Push, PR, weekly | GitHub CodeQL static analysis |
| [Scheduled](.github/workflows/scheduled.yml) | Daily, weekly | Daily: full test suite, coverage, validation of all platforms, simulator smoke tests. Weekly: full tests, coverage, `pip-audit` dependency audit, docs check |
| [Docs](.github/workflows/docs.yml) | Push, PR, release | Book PDF, promo video, GitHub Pages product page |
| [Release](.github/workflows/release.yml) | `v*` tag | Package, docs and Docker builds, GitHub release, PyPI publish, `release` branch sync |
| [OpenSSF Scorecard](.github/workflows/scorecard.yml) | Weekly, push to `master` | Supply-chain security scoring |

On a pull request, the CI, CodeQL and Docs jobs run only after the pull
request has an approving review; before that only the PR policy checks and
the workflow allowlist guard run.

Report vulnerabilities as described in [SECURITY.md](SECURITY.md).

<!-- begin: release-model (audit-2026-05) -->
## Release model

`master` is the line of development; every PR lands here. `release` is a
rolling pointer to the latest released `vX.Y.Z` tag, updated automatically
by the `sync` job in [`.github/workflows/release.yml`](.github/workflows/release.yml).
Tags are immutable.

See [embeddedos-org/.github/STANDARDS.md](https://github.com/embeddedos-org/.github/blob/master/STANDARDS.md)
for the org-wide tag scheme and release model.
<!-- end: release-model (audit-2026-05) -->

## Related EoS repositories

[eos](https://github.com/embeddedos-org/eos) (OS: HAL, kernel, drivers, services) ·
[eBoot](https://github.com/embeddedos-org/eBoot) (bootloader) ·
[ebuild](https://github.com/embeddedos-org/ebuild) (build system) ·
[eFirmware](https://github.com/embeddedos-org/eFirmware) (`.efw` image format) ·
[eIPC](https://github.com/embeddedos-org/eIPC) (IPC) ·
[eAI](https://github.com/embeddedos-org/eAI) (AI layer) ·
[eNI](https://github.com/embeddedos-org/eNI) (neural interface) ·
[eDB](https://github.com/embeddedos-org/eDB) (data and storage) ·
[eApps](https://github.com/embeddedos-org/eApps) (apps) ·
[EoStudio](https://github.com/embeddedos-org/EoStudio) (design suite)

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) and the
[Code of Conduct](CODE_OF_CONDUCT.md). Run `make lint` and `make test` before
opening a pull request.

## License

MIT License — Copyright (c) 2024-2026 EmbeddedOS (EoS) Research Foundation.
See [LICENSE](LICENSE) and [NOTICE](NOTICE).
