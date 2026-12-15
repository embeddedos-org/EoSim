# EoSim: Dependency graph

- Status: Proposed
- Last verified against: master at 03c8820
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Build and runtime dependencies

All Python dependency specifiers are declared in [`pyproject.toml`](../../pyproject.toml); no other dependency manifest exists at 03c8820.

| Dependency | Specifier | Where declared | Needed for |
| --- | --- | --- | --- |
| Python | `>=3.9` | `pyproject.toml` `requires-python` | Everything; CI tests 3.11 to 3.13 ([`ci.yml`](../../.github/workflows/ci.yml)) |
| setuptools, wheel | `setuptools>=68.0`, `wheel` | `pyproject.toml` `[build-system]` | Building the sdist and wheel |
| click | `>=8.0` | `pyproject.toml` `dependencies` | CLI |
| PyYAML | `>=6.0` | `pyproject.toml` `dependencies` | Platform registry, checks, scenarios |
| pytest, pytest-cov | `>=7.0`, `>=4.0` | extra `dev` | Tests |
| ruff | `==0.16.9` | extra `dev`; also installed with the same pin in `ci.yml` job `lint` | Lint and format |
| matplotlib | `>=3.5` | extra `viz` | Plots |
| pyelftools | `>=0.29` | extra `elf` | ELF loading |
| pyserial | `>=3.5` | extra `hil` | Serial bridge, HIL |
| fastapi, uvicorn | `>=0.100`, `>=0.23` | extra `api` | REST API |
| doxypypy | `>=0.8` | extra `docs` | Doxygen filter |
| Tkinter | Standard library (not declared) | [`eosim/gui/tk_app.py`](../../eosim/gui/tk_app.py) | GUI |

External tools (not Python packages; resolved on `PATH` at run time):

| Tool | Resolution | Used by |
| --- | --- | --- |
| QEMU `qemu-system-<arch>` | `_find_qemu` in [`eosim/cli/main.py`](../../eosim/cli/main.py); [`eosim/core/host.py`](../../eosim/core/host.py); Debian packages in [`Dockerfile`](../../Dockerfile) | QEMU platforms (10) |
| Espressif QEMU fork | `PATH`, then `$IDF_TOOLS_PATH` or `~/.espressif` (`_espressif_tools_dir` in [`eosim/cli/main.py`](../../eosim/cli/main.py)) | `esp32-qemu` |
| Renode | `shutil.which("renode")` ([`eosim/cli/main.py`](../../eosim/cli/main.py), [`eosim/engine/backend.py`](../../eosim/engine/backend.py)) | Renode platforms (4) |
| OpenOCD | `OpenOCDManager.find_openocd` ([`eosim/integrations/openocd.py`](../../eosim/integrations/openocd.py)) | HIL |
| CMake | `find_cmake` ([`eosim/integrations/eos_runner.py`](../../eosim/integrations/eos_runner.py)) | `eosim eos build`, MCP `sim_build` |
| X-Plane, Gazebo, OpenFOAM, CARLA, AirSim, ROS 2 (`rclpy`), ns-3, MATLAB, Verilator | Per-adapter probes in [`eosim/integrations/`](../../eosim/integrations/) | Bridge engines |
| Doxygen, Graphviz | `apt-get` in `ci.yml` job `docs` | Documentation build |

EoSim does not record external-tool versions in its run outputs at 03c8820.

## Organisation repositories consumed and consuming

| Repository | Direction | Mechanism today | Design (target) |
| --- | --- | --- | --- |
| eos | Consumed | `eosim eos find\|build\|test` and MCP `sim_build` locate an EoS tree (`EOS_SOURCE` or `./eos`) and run CMake ([`eosim/integrations/eos_runner.py`](../../eosim/integrations/eos_runner.py)) | EB:B12: native EoS kernel and vendor-target results are separate evidence records |
| eApps | Consumed | `eosim eos test-suite` runs the eApps Python tests from a located source tree ([`eosim/cli/main.py`](../../eosim/cli/main.py)) | No design statement |
| All workspace repositories | Consumed | `eosim ecosystem` discovers every Git repository in a workspace and builds and tests it ([`eosim/integrations/ecosystem.py`](../../eosim/integrations/ecosystem.py)) | No design statement; composition is owned by embeddedos-stack (ADR-203) |
| `.github` | Consumed | Reusable workflows: `linked-issue-policy.yml` (pinned to a commit in [`linked-issue.yml`](../../.github/workflows/linked-issue.yml)) and `reusable-server-json.yml` ([`server-json.yml`](../../.github/workflows/server-json.yml)) | Workflow guard and approval gate called from `ci.yml` (end-to-end flow "CI lanes") |
| ebuild | Consuming (target) | None. No code in `eosim/` reads an ebuild plan or result | EI22: ebuild-to-EoSim connector passing the built image and fixture metadata; ebuild collects EoSim receipts (ADR-201 EP5) |
| ePhysicalAI-PCB-Hardware-Designs | Consumed (target) | None. Platform YAML is hand-written; no board ID field | ADR-206, EC04: descriptors carry board IDs resolving at a pinned commit |
| embeddedos-stack | Consuming (target) | None | EC06 consumer; profiles mark EoSim as an engineering dependency (ADR-201, EI08) |
| Release reviewers, portals | Consuming (target) | None | EC06 consumers |

## Dependency diagram

```mermaid
flowchart LR
  subgraph py["Python (pyproject.toml)"]
    pyclick["click >=8.0"]
    pyyaml["PyYAML >=6.0"]
    extras["extras: fastapi, uvicorn, pyserial, pyelftools, matplotlib"]
  end
  subgraph tools["External tools on PATH"]
    qemu["qemu-system-*"]
    renode["Renode"]
    openocd["OpenOCD"]
    cmake["CMake"]
    bridges["X-Plane / Gazebo / OpenFOAM / CARLA / AirSim / ROS 2"]
  end
  eosim["EoSim"]
  eosim --> pyclick
  eosim --> pyyaml
  eosim -.-> extras
  eosim --> qemu
  eosim --> renode
  eosim --> openocd
  eosim --> cmake
  eosim -.-> bridges
  eosim -- "eosim eos build/test" --> eos["eos"]
  eosim -- "eos test-suite" --> eapps["eApps"]
  eosim -- "reusable workflows" --> gh[".github"]
  ebuild["ebuild"] -. "target: EI22 connector" .-> eosim
  hw["ePhysicalAI-PCB-Hardware-Designs"] -. "target: board IDs (ADR-206)" .-> eosim
  eosim -. "target: EC06 receipts" .-> stack["embeddedos-stack"]
```

## Licence notes

- EoSim is MIT-licensed: [`LICENSE`](../../LICENSE), `license = {text = "MIT"}` in [`pyproject.toml`](../../pyproject.toml), [`NOTICE`](../../NOTICE).
- External engines and tools are invoked as separate processes and are not redistributed by the Python package. The container image built from [`Dockerfile`](../../Dockerfile) does include distribution QEMU packages; their licences are not recorded in this repository (not verified here).
- `release.yml` is written to generate CycloneDX and SPDX SBOMs at release time. `release.yml` runs have failed on every tag since v1.3.0 (EOSIM-01), and the latest GitHub release, v3.0.2, carries only a promotional video asset (`gh release view v3.0.2`, 2026-12-15), so no SBOM is published for the current tree.
- EC07 asks for dependency and licence fields in the component release record (target).

## Current state

- Runtime core needs only click and PyYAML; every other capability is an optional extra or an external tool.
- Version sources disagree: `3.1.0` in [`pyproject.toml`](../../pyproject.toml), [`eosim/__init__.py`](../../eosim/__init__.py) and [`server.json`](../../server.json); `3.0.1` in [`Makefile`](../../Makefile) (`VERSION`); the latest tag is `v3.0.2`; [`SECURITY.md`](../../SECURITY.md) names v3.0.1.
- No organisation repository consumes EoSim through a declared interface at 03c8820.

## Target state (v10.2.1)

- EoSim consumes an ebuild task result (EC05) carrying the built image and fixture metadata for the ES02 fixture, and boots it in a named emulator (EI22, ADR-209).
- Platform descriptors are derived from hardware-repository board facts and carry board IDs (ADR-206, EC04); a CI derivation check runs in `ci.yml` (ADR-206 verification table).
- One version source per component, checked at release by a tag-equals-version step (EC07, EI06).
- Receipts record emulator and tool versions (EC06), so external-tool versions become part of the evidence.

## Gaps

| Gap | Evidence | Design reference | Tracked by |
| --- | --- | --- | --- |
| No ebuild-to-EoSim connector; EoSim reads no ebuild plan, task result or fixture metadata | No reference to an ebuild interface in `eosim/` (search at 03c8820) | EI22, ES02, EC05 | EI22 ([ebuild#572](https://github.com/embeddedos-org/ebuild/issues/572)) |
| Platform descriptors carry no board ID and are not derived from hardware-repository facts (EC04) | [`eosim/platforms/`](../../eosim/platforms/) (no `board_id` field), [`eosim/core/platform.py`](../../eosim/core/platform.py) | ADR-206 consequence and verification row; EC04 | [EoSim#193](https://github.com/embeddedos-org/EoSim/issues/193) (ADR-206 cites EI13, which does not list EoSim) |
| Version sources disagree (3.1.0, 3.0.1, tag v3.0.2) | [`pyproject.toml`](../../pyproject.toml), [`Makefile`](../../Makefile), [`SECURITY.md`](../../SECURITY.md) | EC07 single version source; EI06 tag-equals-version | EI06 ([ebuild#569](https://github.com/embeddedos-org/ebuild/issues/569)) |
