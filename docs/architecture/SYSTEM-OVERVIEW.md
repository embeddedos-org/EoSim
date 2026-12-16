# EoSim: System overview

- Status: Proposed
- Last verified against: master at 03c8820
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Purpose and scope

EoSim is a Python toolkit for simulating and testing embedded targets before or alongside real hardware ([`README.md`](../../README.md), opening paragraph). At 03c8820 it provides:

- a YAML **platform registry**: 161 `platform.yml` files under [`eosim/platforms/`](../../eosim/platforms/), loaded by [`eosim/core/platform.py`](../../eosim/core/platform.py) and queried through [`eosim/core/registry.py`](../../eosim/core/registry.py); 46 platforms also have a `tests.yml` check list;
- the **`eosim` CLI** ([`eosim/cli/main.py`](../../eosim/cli/main.py), entry point `eosim = "eosim.cli.main:cli"` in [`pyproject.toml`](../../pyproject.toml));
- **engine launchers** for QEMU (10 platforms) and Renode (4 platforms), and a **native behavioural engine** (147 platforms) ([`eosim/engine/backend.py`](../../eosim/engine/backend.py), [`eosim/engine/native/`](../../eosim/engine/native/)); the README states the native CPU model decodes only a handful of 32-bit ARM instructions ([`README.md`](../../README.md), "Status");
- **domain simulators** (vehicle, drone, medical, industrial and others) under [`eosim/engine/native/simulators/`](../../eosim/engine/native/simulators/);
- **HIL helpers** built on OpenOCD and pyserial ([`eosim/integrations/openocd.py`](../../eosim/integrations/openocd.py), [`eosim/integrations/serial_bridge.py`](../../eosim/integrations/serial_bridge.py), [`eosim/integrations/hil_session.py`](../../eosim/integrations/hil_session.py));
- a **stdio MCP server** with 8 tools ([`eosim/mcp/server.py`](../../eosim/mcp/server.py), [`eosim/mcp/tools.py`](../../eosim/mcp/tools.py), registry metadata [`server.json`](../../server.json));
- an optional **REST and WebSocket API** on FastAPI ([`eosim/api/`](../../eosim/api/), extra `api` in [`pyproject.toml`](../../pyproject.toml));
- an optional **Tkinter GUI** ([`eosim/gui/`](../../eosim/gui/));
- an **EoS and ecosystem runner** that builds and tests EoS source trees and every repository found in a workspace ([`eosim/integrations/eos_runner.py`](../../eosim/integrations/eos_runner.py), [`eosim/integrations/ecosystem.py`](../../eosim/integrations/ecosystem.py)).

In the organisation design EoSim is the EP5 simulation owner (ADR-201) and the producer of test receipts (EC06, ADR-208).

## Out of scope

- **Signing and release authority.** The ownership table in `architecture.md` §2 lists signing as explicitly not owned by EoSim (ADR-205).
- **Promoting a mock or timeout to a hardware pass** (ownership table; ADR-208 rule 3). A simulator result is never hardware evidence (end-to-end flow stage 5, "Do not").
- **Native build orchestration.** Building target images is ebuild's role (EP4); EoSim receives the built image (EI22).
- **Canonical hardware facts.** Board facts live in ePhysicalAI-PCB-Hardware-Designs; EoSim descriptors are derived from them (ADR-206).
- **Certification.** The README states that nothing in the repository is certified ([`README.md`](../../README.md), "Status").

Directories that ship alongside the package but are not part of the simulation core: a browser extension ([`extension/`](../../extension/)), mobile and app shells ([`mobile/`](../../mobile/), [`android/`](../../android/), [`ios/`](../../ios/)), enterprise deployment templates ([`enterprise/`](../../enterprise/)) and promotional media generators ([`promo/`](../../promo/)). Each has a subsection in [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#subsystems) (S26, S27, S31). The organisation design places none of the client shells or enterprise templates; that is recorded as a gap below.

## Context diagram

```mermaid
flowchart TB
  subgraph org["embeddedos-org ecosystem"]
    ebuild["ebuild (EP4 build, EP5 receipt collection)"]
    eos["eos (runtime source tree)"]
    hw["ePhysicalAI-PCB-Hardware-Designs (board facts, EC04)"]
    stack["embeddedos-stack (composer)"]
    studio["EoStudio (IDE)"]
  end
  subgraph eosim["EoSim"]
    cli["eosim CLI"]
    mcp["MCP server (stdio)"]
    api["REST / WebSocket API"]
    reg["platform registry (YAML)"]
    eng["engine backends + native engine"]
    hilc["HIL helpers"]
  end
  subgraph ext["Outside the ecosystem"]
    qemu["QEMU"]
    renode["Renode"]
    openocd["OpenOCD + debug adapter"]
    board["physical target board"]
    bridges["X-Plane / Gazebo / OpenFOAM / CARLA / AirSim / ROS 2"]
    agent["MCP client (AI agent)"]
  end
  cli --> reg
  cli --> eng
  cli --> hilc
  mcp --> cli
  api --> eng
  eng --> qemu
  eng --> renode
  eng --> bridges
  hilc --> openocd --> board
  agent --> mcp
  cli -- "eosim eos build/test" --> eos
  ebuild -. "target: image + fixture metadata (EI22)" .-> cli
  hw -. "target: board IDs (ADR-206, EC04)" .-> reg
  eng -. "target: EC06 receipts" .-> stack
  studio -. "no integration found at 03c8820" .-> cli
  ghaction[".github install-eosim action (component CI)"] -- "installs a tagged EoSim" --> cli
```

The dotted edges are target-state links from the organisation design; none exists in code at 03c8820. A repository-wide search for `ebuild` in `eosim/` finds only an option help string and a comment ([`eosim/cli/main.py`](../../eosim/cli/main.py), [`eosim/integrations/ecosystem.py`](../../eosim/integrations/ecosystem.py)).

## Deployment or build targets

| Target | Definition | Evidence of it being built |
| --- | --- | --- |
| Python sdist and wheel `embeddedos-eosim` 3.1.0 | [`pyproject.toml`](../../pyproject.toml) (setuptools; package data for platform YAML) | `ci.yml` job `build` runs `python -m build` and `twine check`; run 49419927395 on 03c8820 concluded success |
| Container image `ghcr.io/embeddedos-org/eosim` | [`Dockerfile`](../../Dockerfile) (multi-stage; installs `qemu-system-*` packages) | Built only by `release.yml` job `docker` on tags; release runs have failed on every recorded tag run (v1.0.0 to v3.0.2, `gh run list --workflow release.yml`) (EOSIM-01) |
| Compose, Helm and Kubernetes templates | [`docker-compose.yml`](../../docker-compose.yml), [`enterprise/helm/`](../../enterprise/helm/), [`enterprise/k8s/`](../../enterprise/k8s/) | No workflow references them at 03c8820 (search for `helm`, `k8s`, `compose` in `.github/workflows/`); whether they deploy is not verified |
| MCP registry entry | [`server.json`](../../server.json) | Validated by [`server-json.yml`](../../.github/workflows/server-json.yml) |
| Documentation (Doxygen, book, site) | [`docs/Doxyfile`](../Doxyfile), [`mkdocs.yml`](../../mkdocs.yml), [`docs/book/`](../book/) | `ci.yml` job `docs`; [`book-build.yml`](../../.github/workflows/book-build.yml) |

Supported host Python versions: `requires-python = ">=3.9"` ([`pyproject.toml`](../../pyproject.toml)); the `ci.yml` `test` matrix runs 3.11, 3.12 and 3.13 on Ubuntu, Windows and macOS.

## Current state

- **Maturity.** Audited Alpha (adoption map). Repository status statements say Beta ([`README.md`](../../README.md), [`pyproject.toml`](../../pyproject.toml) classifier) and [`SECURITY.md`](../../SECURITY.md) labels 3.0.x "Production Release (v3.0.1)". GitHub releases v1.0.0 and v1.4.0 are titled "Production Release" and "Production Ready" (`gh release list -R embeddedos-org/EoSim`, 2026-12-15).
- **Version.** `3.1.0` in [`pyproject.toml`](../../pyproject.toml), [`eosim/__init__.py`](../../eosim/__init__.py) and [`server.json`](../../server.json); `VERSION := 3.0.1` in [`Makefile`](../../Makefile); latest tag `v3.0.2`; [`CHANGELOG.md`](../../CHANGELOG.md) has an `[Unreleased]` section.
- **Simulation evidence.** No workflow under [`.github/workflows/`](../../.github/workflows/) installs `qemu-system-*` or Renode, or invokes `eosim run` or `eosim test` (search of the workflow files at 03c8820 returns no match). QEMU and Renode paths are exercised in unit tests with a substituted `subprocess.run` ([`tests/unit/test_backend_engines.py`](../../tests/unit/test_backend_engines.py)).
- **Hosted-service statements.** [`eosim/__init__.py`](../../eosim/__init__.py), [`eosim/api/server.py`](../../eosim/api/server.py), [`eosim/config/production.py`](../../eosim/config/production.py) and [`extension/README.md`](../../extension/README.md) name production API endpoints and regions under `eosim.io`, and the package docstring describes EoSim as superseding "250+ industry tools". Nothing in the repository evidences a hosted service or that comparison: not verified.
- **Existing architecture note.** [`docs/architecture.md`](../architecture.md) describes "52+ hardware targets", "7 engine classes" and "19 domain simulators"; the registry holds 161 platform definitions and [`eosim/engine/backend.py`](../../eosim/engine/backend.py) defines ten engine classes (Renode, QEMU, EoSim native, X-Plane, Gazebo, OpenFOAM, CARLA, AirSim, ROS 2 and QEMU live); [`eosim/engine/native/simulators/`](../../eosim/engine/native/simulators/) holds 52 simulator modules.

## Target state (v10.2.1)

- EoSim is the EP5 simulation and HIL owner and produces typed test receipts (EC06) per exact target, operation and artifact (ADR-201, ADR-208, EB:B11).
- A real emulator boot job runs in an allowlisted workflow (`scheduled.yml` or `ci.yml`), naming the emulated machine (EI22, ADR-208 verification table).
- EoSim receives built images and fixture metadata from ebuild through a connector (EI22, ES02) and reports target capability records (EC02, EB:B11).
- Board descriptors carry board IDs that resolve in ePhysicalAI-PCB-Hardware-Designs (ADR-206).
- Public status statements use the organisation maturity scale and link evidence; releases are not titled "Production Ready" (EI16, ADR-208 rule 6).
- Release reaches a green, signed, tag-triggered path (ADR-204, EOSIM-01, EI06).
- Simulation is an engineering dependency in stack profiles, never a runtime artifact (ADR-201 verification row, EI08).

## Gaps

| Gap | Evidence | Design reference | Tracked by |
| --- | --- | --- | --- |
| Status statements claim Beta and "Production Release"; GitHub releases v1.0.0 and v1.4.0 are titled "Production Release" and "Production Ready"; audited maturity is Alpha | [`README.md`](../../README.md), [`pyproject.toml`](../../pyproject.toml), [`SECURITY.md`](../../SECURITY.md); `gh release list` output | EI16, ADR-208 rule 6 | EI16 ([.github#57](https://github.com/embeddedos-org/.github/issues/57)) |
| Hosted production API, regional endpoints and "supersedes 250+ industry tools" are stated without evidence | [`eosim/__init__.py`](../../eosim/__init__.py), [`eosim/api/server.py`](../../eosim/api/server.py), [`extension/README.md`](../../extension/README.md) | EI16, ADR-208 rule 6 | EI16 ([.github#57](https://github.com/embeddedos-org/.github/issues/57)) |
| [`docs/architecture.md`](../architecture.md) contradicts the code (target, engine and simulator counts, check types, artifact module name); this set now links it and marks it superseded ([README.md](README.md#repository-local-adrs-and-design-documents)), but the file itself is unchanged | [`docs/architecture.md`](../architecture.md) versus [`eosim/platforms/`](../../eosim/platforms/) and [`eosim/engine/backend.py`](../../eosim/engine/backend.py) | EI17 (documented architecture) | [EoSim#193](https://github.com/embeddedos-org/EoSim/issues/193) |
| Client shells, enterprise templates and endpoint constants describe a hosted EoSim service; the design places EoSim only in the engineering plane (EP5, Z5) and gives these parts no zone or plane | [`extension/`](../../extension/), [`mobile/`](../../mobile/), [`android/`](../../android/), [`ios/`](../../ios/), [`enterprise/`](../../enterprise/), [`eosim/config/production.py`](../../eosim/config/production.py) | ADR-201, ADR-207, EI30 | tracked in [EoSim#193](https://github.com/embeddedos-org/EoSim/issues/193) (claims part: EI16) |
