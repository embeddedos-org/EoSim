# EoSim: Security architecture

- Status: Proposed
- Last verified against: master at 03c8820
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

This file describes assets, trust boundaries, controls that exist and controls the organisation design requires. Vulnerability reports follow [`SECURITY.md`](../../SECURITY.md).

## Assets

| Asset | Why it matters | Where it lives |
| --- | --- | --- |
| Firmware images and staged copies | Integrity of what is simulated or programmed | Caller-supplied paths; `out/firmware/<platform>/` with a sha256 sidecar ([`eosim/mcp/tools.py`](../../eosim/mcp/tools.py)) |
| Platform descriptors and checks | Correct descriptors are the basis of correct evidence | [`eosim/platforms/`](../../eosim/platforms/) |
| Run logs, session records, results | Evidence integrity (ADR-208) | `out/logs/` ([DATA-FLOW.md](DATA-FLOW.md#data-objects-and-formats)) |
| Physical targets and debug adapters on the bench | Hardware can be reprogrammed or halted | Reached through OpenOCD and serial ports ([`eosim/integrations/`](../../eosim/integrations/)) |
| Source trees built by the EoS and ecosystem runners | Their build systems run on the host | Workspace directories passed to `eosim eos` and `eosim ecosystem` |
| Release artifacts | Users install them | Wheel and sdist, container image, checksums, SBOMs, signature bundles ([`.github/workflows/release.yml`](../../.github/workflows/release.yml)) |
| Publishing identities | Control who can publish under the project name | PyPI project `embeddedos-eosim`, GHCR package, GitHub releases |

## Trust boundaries and zones

ADR-207 and `architecture.md` §5.3 place engineering, CI, simulation and offline signing in zone **Z5**; agents and MCP servers that agents call are **Z3** actors. EoSim is a Z5 component that exposes agent-facing tools.

```mermaid
flowchart LR
  subgraph z3["Z3: agents and MCP clients"]
    agent["AI agent (MCP client)"]
  end
  subgraph z5["Z5: engineering, CI, simulation"]
    mcp["eosim.mcp (stdio)"]
    cli["eosim CLI"]
    api["REST / WebSocket service"]
    procs["emulators, OpenOCD, CMake (child processes)"]
    plugins["plugin directories (in-process code)"]
    ci["CI workflows"]
    rel["release.yml signing and publishing"]
  end
  subgraph bench["Bench hardware"]
    probe["debug adapter + target board"]
  end
  subgraph pub["Public distribution"]
    pypi["PyPI"]
    ghcr["GHCR"]
  end
  agent -- "B1: stdio JSON-RPC" --> mcp
  mcp --> cli
  cli -- "B2: process boundary" --> procs
  procs -- "B3: physical programming" --> probe
  client["HTTP / WebSocket client"] -- "B4: network" --> api
  plugins -- "B5: code loaded into the process" --> cli
  ci -- "B6: CI to release identity" --> rel
  rel --> pypi
  rel --> ghcr
```

| Boundary | Crossing | Design rule |
| --- | --- | --- |
| B1 Agent to MCP tools | Agent-chosen tool names and arguments | Agent tools use allowlisted schemas and approvals tied to actual arguments (`architecture.md` §5.2 "Agent tools"); Z3 admission (EI14) |
| B2 EoSim to child processes | Command lines built from platform data and caller input | Engineering path: native tool adapters and test interfaces, no general production tool execution (`architecture.md` §5.2 "Engineering") |
| B3 Bench programming | Firmware written to a physical target | Programming through one owner (EI21); authorised programming and recovery (ES05, ADR-209); separated build, maintenance, factory and runtime authorities (EI10, EC09) |
| B4 Clients to the REST and WebSocket service | HTTP requests and WebSocket messages | Scoped admin API with authenticated metadata (`architecture.md` §5.2 "Artifacts and admin"); zone rules of ADR-207 |
| B5 Plugin code | Python files imported from configured directories | Engineering path: native tool adapters, test interfaces, signed bundles, authorised lab (`architecture.md` §5.2 "Engineering") |
| B6 CI to release | Build outputs become signed, published artifacts | Release review and signing outside agent and untrusted CI identity (`architecture.md` §5.3 Z5); untrusted pull requests cannot sign (EI06) |

## Identities, keys and signing

- EoSim holds no signing key material in the repository. Release signing in [`release.yml`](../../.github/workflows/release.yml) uses Sigstore cosign keyless signing (`cosign sign-blob --bundle`) with the workflow's OIDC identity (`id-token: write`).
- PyPI publishing uses OIDC trusted publishing (`pypa/gh-action-pypi-publish`) in the GitHub environment `pypi` ([`release.yml`](../../.github/workflows/release.yml), job `publish`).
- The container image is pushed to GHCR from the `docker` job of [`release.yml`](../../.github/workflows/release.yml).
- ADR-205 makes signing a separate authority from drafting and evidence generation. EoSim generates evidence and does not own signing (`architecture.md` §2); whether release signing for EoSim stays in its own `release.yml` or moves to an organisation signing lane is decided under ADR-205 and EI06.

## Supply-chain controls

Present at 03c8820:

| Control | Path |
| --- | --- |
| Release checksums (`SHA256SUMS.txt`), CycloneDX and SPDX SBOMs, cosign signature bundles | [`.github/workflows/release.yml`](../../.github/workflows/release.yml) |
| CodeQL analysis | [`.github/workflows/codeql.yml`](../../.github/workflows/codeql.yml) |
| OSSF Scorecard | [`.github/workflows/scorecard.yml`](../../.github/workflows/scorecard.yml) |
| Linked-issue policy through the `.github` reusable workflow, referenced by commit | [`.github/workflows/linked-issue.yml`](../../.github/workflows/linked-issue.yml) |
| MCP registry metadata validation | [`.github/workflows/server-json.yml`](../../.github/workflows/server-json.yml) |
| Lint tool pinned to an exact version | `ruff==0.16.9` in [`pyproject.toml`](../../pyproject.toml) and [`ci.yml`](../../.github/workflows/ci.yml) |
| Review requirement on every path | [`CODEOWNERS`](../../CODEOWNERS) |

Required by the design: component release records with SBOM and provenance (EC07); publishing only from a green run with a tag-equals-version check (EI06); evidence lanes only in allowlisted workflow files under the workflow guard and approval gate (ADR-208 rule 5, end-to-end flow "CI lanes"); profile admission only for components with no open private findings (EI15).

## Controls present today

| Control | Path |
| --- | --- |
| MCP transport is stdio only; there is no remote MCP endpoint | [`eosim/mcp/server.py`](../../eosim/mcp/server.py), [`server.json`](../../server.json) (`transport: stdio`), [`README.md`](../../README.md) |
| Every MCP request with an `id` must carry protocol `_meta`, else -32602 | [`eosim/mcp/server.py`](../../eosim/mcp/server.py) |
| MCP tool arguments are validated against each tool's `inputSchema` before dispatch; handler exceptions are returned as `ok: false` | `_validate_schema`, `call_tool` in [`eosim/mcp/tools.py`](../../eosim/mcp/tools.py) |
| Side-effecting MCP tools (`sim_launch`, `sim_build`, `sim_flash`, `gpio_poke`) default to dry-run | [`eosim/mcp/tools.py`](../../eosim/mcp/tools.py) |
| `gpio_poke` refuses exited or unknown sessions | [`eosim/mcp/tools.py`](../../eosim/mcp/tools.py), [`README.md`](../../README.md) |
| `net_capture` works offline on a recorded file, bounds packet count and returns no payloads | [`eosim/mcp/tools.py`](../../eosim/mcp/tools.py) |
| Staged firmware gets a sha256 sidecar | `sim_flash` in [`eosim/mcp/tools.py`](../../eosim/mcp/tools.py) |
| OpenOCD Tcl arguments are escaped as single Tcl words | `_tcl_word` in [`eosim/integrations/openocd.py`](../../eosim/integrations/openocd.py) |
| `--dry-run` is an explicit opt-in and runs that execute nothing never print PASSED | `run`, `_run_qemu`, `_run_eosim` in [`eosim/cli/main.py`](../../eosim/cli/main.py) |
| Container runs as a non-root user (`eosim`, UID 1000) from a multi-stage build | [`Dockerfile`](../../Dockerfile) |
| Private vulnerability reporting channel | [`SECURITY.md`](../../SECURITY.md) |

## Controls the design requires

- **Agent-tool admission (Z3, EI14).** Separate identity, tool allowlist, no ambient credentials, token, spend, time and device budgets, and boundary tests before an MCP tool surface enters a profile (`architecture.md` §5.3).
- **Approvals bound to arguments.** Agent tool calls that change state carry approvals tied to the actual arguments (`architecture.md` §5.2).
- **Single programming owner (EI21, ADR-205).** Bench programming goes through the owner chosen under EI21; programming and installation follow EC09 with separated authorities (EI10).
- **Evidence integrity (ADR-208).** Receipts carry raw artifact digests, tool versions and environment; a cached result is never marked fresh; simulation evidence is never a hardware gate pass.
- **Signing separation (ADR-205).** Signing is a separate authority; untrusted pull requests cannot sign (EI06).
- **Profile admission (EI15).** Components with open private security findings cannot enter a profile until those findings are fixed or owner-accepted.
- **Claims (ADR-208 rule 6, EI16).** Security-standard names on analysis helpers are not presented as compliance without scope and an independent process.

## Private advisories

Open security findings are tracked through private security advisories (backlog item EI15); this document does not describe them.

## Current state

- EoSim runs in the engineering zone (Z5) and exposes an agent-facing stdio MCP surface, an optional network-facing REST and WebSocket service, HIL programming and workspace build runners (paths above).
- Release supply-chain steps (checksums, SBOMs, keyless signatures, OIDC publishing) are defined in `release.yml`; because release runs have failed on every tag since v1.3.0 (EOSIM-01), no signed EoSim artifact is published for the current tree.
- No ratification or reference record for ADR-205 exists (no `decisions/` directory).

## Target state (v10.2.1)

- Each boundary B1 to B6 is governed by the design rule in the table above, with the record of how EoSim meets it kept in this file.
- The MCP surface has a Z3 admission record (EI14) before any profile includes it.
- HIL programming is a thin wrapper over, or is, the single programming owner (EI21).
- A ratified reference record for ADR-205 exists in `decisions/` (adoption issue).

## Gaps

These are design and process gaps only; they are not security findings.

| Gap | Evidence | Design reference | Tracked by |
| --- | --- | --- | --- |
| No Z3 admission record for EoSim's MCP tool surface | [`eosim/mcp/`](../../eosim/mcp/); no admission record in the repository | EI14; `architecture.md` §5.3 | EI14 ([eFlow#30](https://github.com/embeddedos-org/eFlow/issues/30)) |
| No ADR-205 reference record | No `decisions/` directory | ADR-205 consequence for EoSim | [EoSim#192](https://github.com/embeddedos-org/EoSim/issues/192) |
