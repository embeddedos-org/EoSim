# EoSim: Architecture document set

- Status: Proposed
- Last verified against: master at 03c8820
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

This directory is the architecture document set for EoSim, written to the organisation [architecture template](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/architecture-template.md). The [adoption map](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/adoption-map.md) assigns EoSim the **full set** (EI17). The adoption map names no specific `architecture.md` section as a seed for EoSim; this set therefore takes its target statements from the EoSim row of the repository ownership table ([architecture.md §2](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/architecture.md#2-repository-and-artifact-ownership)), the evidence rules in [architecture.md §11](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/architecture.md#11-evidence-and-lts-across-the-ecosystem) and stage 5 of the [end-to-end flow](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/end-to-end-flow.md).

The existing single-file overview [`docs/architecture.md`](../architecture.md) predates this set and is not replaced by it; see the gaps in [SYSTEM-OVERVIEW.md](SYSTEM-OVERVIEW.md#gaps).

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
| [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md) | Components, public interfaces (CLI, MCP, REST, WebSocket, HIL), extension points |
| [DATA-FLOW.md](DATA-FLOW.md) | Platform records, firmware, logs, session records, manifests and evidence |
| [DEPENDENCY-GRAPH.md](DEPENDENCY-GRAPH.md) | Python and external-tool dependencies, organisation repositories, licences |
| [EXECUTION-FLOW.md](EXECUTION-FLOW.md) | Entry points, run and test sequences, CI and release, end-to-end stages |
| [ERROR-HANDLING.md](ERROR-HANDLING.md) | Exit codes, timeouts, pass, fail and not-run semantics (ADR-208) |
| [SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md) | Assets, trust boundaries, controls present and controls required |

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

Key adoption actions from the adoption map: unexpected timeout returns non-pass in both engine backends and the inverted test is fixed (M04, EI04); real QEMU or Renode boot job (EI22); record MCP, REST and HIL surfaces (this set, [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#public-interfaces)); green release (EOSIM-01); correct the compliance claim (EOSIM-04, EI16).

## Repository-local ADRs

None. No `decisions/`, `docs/adr/` or `adr/` directory exists at 03c8820. EI17 asks wave 1 repositories for an ADR directory (`decisions/`) holding the ratification records.

## How to keep the set current

- Update the "Last verified against" line in every file when a statement is re-checked against a newer commit, and re-check every cited path.
- When a backlog item listed above closes, move its statement from "Target state" to "Current state" in the affected file and cite the evidence (workflow job or file).
- Any new public surface (CLI command, MCP tool, REST route, HIL command) is added to [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#public-interfaces) in the same pull request.
- Lint with `npx -y markdownlint-cli2 "docs/architecture/*.md"` using the organisation `.markdownlint.json`.

## Organisation design

- Package: <https://github.com/embeddedos-org/.github/tree/master/docs/ecosystem>
- End-to-end flow: <https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/end-to-end-flow.md>
- Adoption issue: [embeddedos-org/EoSim#192](https://github.com/embeddedos-org/EoSim/issues/192)
- Backlog issues: [EoSim#190](https://github.com/embeddedos-org/EoSim/issues/190) (EB:B11), [EoSim#191](https://github.com/embeddedos-org/EoSim/issues/191) (EI04), [eos#616](https://github.com/embeddedos-org/eos/issues/616) (EB:B12), [ebuild#566](https://github.com/embeddedos-org/ebuild/issues/566) (EB:B16), [embeddedos-stack#68](https://github.com/embeddedos-org/embeddedos-stack/issues/68) (EI08), [.github#57](https://github.com/embeddedos-org/.github/issues/57) (EI16), [ebuild#571](https://github.com/embeddedos-org/ebuild/issues/571) (EI17), [eOffice#140](https://github.com/embeddedos-org/eOffice/issues/140) (EI21), [ebuild#572](https://github.com/embeddedos-org/ebuild/issues/572) (EI22)

## Gap tracking

The gaps in this set that no existing backlog item covered are tracked in [EoSim#193](https://github.com/embeddedos-org/EoSim/issues/193) (one checklist; P1 gaps have their own linked issues). Organisation-level gaps found in the same pass became backlog items EI27 to EI35 in the [ecosystem backlog](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/backlog/ecosystem-backlog.yaml).

## Gaps

| Gap | Evidence | Design reference | Tracked by |
| --- | --- | --- | --- |
| No ADR directory and no ratification or reference records for ADR-208 (R), ADR-201, ADR-204, ADR-205, ADR-206 and ADR-209 | No `decisions/` or `docs/adr/` directory at 03c8820 | EI17; adoption map row | [EoSim#192](https://github.com/embeddedos-org/EoSim/issues/192) |
| Priority inversion: EI08 (P0) depends on EB:B11 (P1), EoSim's primary HIL evidence item; the design leaves the choice open | Backlog items EI08 and EB:B11; open decision OD-10 | OD-10 | OD-10 (open decision, no backlog item) |
