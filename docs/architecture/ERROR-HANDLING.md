# EoSim: Error handling

- Status: Proposed
- Last verified against: master at 03c8820
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Error model and codes

### CLI exit codes

From [`eosim/cli/main.py`](../../eosim/cli/main.py):

| Exit code | Meaning | Where |
| --- | --- | --- |
| 0 | Run passed (`PASSED`), or explicit `--dry-run` on a QEMU platform (`DRY RUN — qemu was not executed`), or `eosim test` with no checks (`Result: 0/0 passed`) | `_run_qemu`, `_run_renode`, `_run_eosim`, `test` |
| 1 | Platform not found; unknown engine; firmware not loadable; non-zero emulator exit; timeout without the expected text; native run stopped for any reason other than `halted`; any failed check; HIL flash failure or exception | same, plus `hil_flash` |
| 2 | Nothing was executed: QEMU binary not installed (`QEMU NOT INSTALLED`); native engine without firmware (`NO FIRMWARE`); `--dry-run` requested for a non-QEMU engine | `_run_qemu`, `_run_eosim`, `run` |

### Native engine reasons

`VirtualMachine.run()` returns `success` and a `reason` ([`eosim/engine/native/__init__.py`](../../eosim/engine/native/__init__.py)): `halted` (the only success), `timeout`, `cycle-limit`, `undefined-instruction`, `no-firmware`.

### Engine classes

Engine classes return a `SimResult` whose single `success` boolean is the outcome ([`eosim/engine/backend.py`](../../eosim/engine/backend.py)). `QemuEngine` reports `success = False` when QEMU is missing. Bridge engines set `success` from whether a connection to the external tool succeeded.

### Checks

`run_checks` returns one `CheckResult(passed, message)` per check; an unknown check type is a failed check ("unknown check type") ([`eosim/tests/runner.py`](../../eosim/tests/runner.py)).

### MCP

From [`eosim/mcp/server.py`](../../eosim/mcp/server.py) and [`eosim/mcp/tools.py`](../../eosim/mcp/tools.py):

| Condition | Response |
| --- | --- |
| Unparseable JSON line | JSON-RPC error -32700 |
| Not a JSON-RPC 2.0 message | -32600 |
| Unknown method, including `initialize` | -32601 |
| Missing or malformed `_meta`, missing `params.name`, non-object arguments | -32602 |
| Unknown tool, schema violation, handler exception | Successful JSON-RPC result with `{"ok": false, "error": ...}`; the server loop keeps running |

### REST API

Missing simulations return HTTP 404 with `{"error": "not_found", "message": ...}` ([`eosim/api/routes.py`](../../eosim/api/routes.py)). Starting the server without FastAPI or Uvicorn raises `RuntimeError` with an install hint ([`eosim/api/server.py`](../../eosim/api/server.py)).

### Ecosystem runner

Statuses PASS, FAIL, SKIP, ERROR and DEPS; the module states that SKIP "means not tested here, which is not a pass" and DEPS is a SKIP caused by missing declared dependencies ([`eosim/integrations/ecosystem.py`](../../eosim/integrations/ecosystem.py)).

## Timeouts and retries

| Path | Timeout | Source |
| --- | --- | --- |
| `eosim run`, `eosim test` | `--timeout`, default 60 s | [`eosim/cli/main.py`](../../eosim/cli/main.py) |
| Native engine | `timeout_s` plus a cycle cap: 10 000 cycles from the CLI launcher, 100 000 from `EoSimEngine` | [`eosim/cli/main.py`](../../eosim/cli/main.py), [`eosim/engine/backend.py`](../../eosim/engine/backend.py) |
| MCP `sim_launch` | `timeout` argument, default 60 s, passed to the spawned run | [`eosim/mcp/tools.py`](../../eosim/mcp/tools.py) |
| Bridge engines | 5 s connect; 1 s availability probe for X-Plane, CARLA and AirSim | [`eosim/engine/backend.py`](../../eosim/engine/backend.py) |
| Ecosystem runner | 900 s build, 900 s test | [`eosim/integrations/ecosystem.py`](../../eosim/integrations/ecosystem.py) |

No retry logic exists in `eosim/` (search for `retry`, `retries`, `backoff` at 03c8820 returns no match).

## Pass, fail and not run

ADR-208 rule 3: an unexpected timeout, missing tool, unavailable, skipped, stale, incomplete or inconclusive result is never a pass. A permitted expected-timeout test asserts a specified result (`architecture.md` §11).

| Situation | `eosim run` (CLI launchers) | `eosim test` (engine classes) | ADR-208 class |
| --- | --- | --- | --- |
| Emulator exits 0 | Pass (QEMU also requires `--expect` text if given) | `success` true | Pass |
| Emulator exits non-zero | Fail, exit 1 | `success` false | Fail |
| Unexpected timeout (QEMU, no `--expect`) | Fail, exit 1 | Counted as success (M04) | Non-pass |
| Expected timeout (QEMU, `--expect` text printed) | Pass | Not supported | Pass only with the asserted result |
| Unexpected timeout (Renode) | Fail, exit 1 | Counted as success (M04) | Non-pass |
| QEMU not installed | Not run, exit 2 | `success` false | Not run |
| Renode not installed | Native engine runs instead | QEMU engine is selected instead | Unavailable (never a pass) |
| Native engine without firmware | Not run, exit 2 | `success` false | Not run |
| `--dry-run` | Not run, exit 0, labelled `DRY RUN` | — | Not run |
| No checks in `tests.yml` | — | `Result: 0/0 passed`, exit 0 | Not run |

The two rows marked M04 are the finding the adoption map names; the `eosim run` paths already return non-pass (`architecture.md` §11). A unit test in [`tests/unit/test_backend_engines.py`](../../tests/unit/test_backend_engines.py) asserts the current engine-class behaviour and is the test EI04 inverts.

```mermaid
flowchart TD
  start["run requested"] --> tool{"declared engine installed?"}
  tool -->|"no, QEMU"| notrun["not run: exit 2"]
  tool -->|"no, Renode"| subst["another engine runs (native or QEMU)"]
  tool -->|"yes"| exec["execute with timeout"]
  exec --> exitc{"process exited?"}
  exitc -->|"rc 0"| pass["pass"]
  exitc -->|"rc != 0"| fail["fail"]
  exitc -->|"timeout"| to{"which path?"}
  to -->|"CLI launcher"| expect{"--expect text seen?"}
  expect -->|"yes"| pass
  expect -->|"no"| fail
  to -->|"engine class (eosim test)"| m04["counted as success today (M04, EI04)"]
  subst --> exec
```

## Recovery and rollback

- Runs are stateless apart from files under `out/`; a failed run leaves its log and needs no rollback ([DATA-FLOW.md](DATA-FLOW.md#persistence)).
- The CLI launchers write partial emulator output to the log on timeout (`_partial_output` in [`eosim/cli/main.py`](../../eosim/cli/main.py)).
- MCP-launched runs are detached processes; `sim_status` reports whether the recorded process is still alive. There is no stop or cleanup tool.
- HIL offers `halt`, `resume`, `reset`, `reset_halt` and `stop` on the OpenOCD session ([`eosim/integrations/openocd.py`](../../eosim/integrations/openocd.py), [`eosim/integrations/hil_session.py`](../../eosim/integrations/hil_session.py)). Recovery of a mis-programmed target is not handled by EoSim.
- The REST API resets an in-memory simulation with `POST /api/v1/simulations/{name}/reset`.

## Logging

- CLI: human-readable lines on stdout and stderr (`click.echo`), plus a per-run log file under `out/logs` ([`eosim/cli/main.py`](../../eosim/cli/main.py)).
- Library modules use Python `logging` (10 modules call `getLogger`); the API server reads `EOSIM_LOG_LEVEL` and enables Uvicorn access logs ([`eosim/api/server.py`](../../eosim/api/server.py)).
- Plugin load and `on_load` failures are logged as warnings and skipped ([`eosim/plugins/loader.py`](../../eosim/plugins/loader.py)).
- No structured (machine-readable) run log is produced.

## Current state

- The CLI launchers separate pass, fail and not run with exit codes 0, 1 and 2, and treat an unexpected timeout as a failure.
- The engine classes reached by `eosim test` collapse outcomes into one boolean and count an unexpected timeout as success for Renode and QEMU (M04).
- When the declared engine is not installed, both paths can substitute another engine without recording the substitution as a different evidence dimension.
- `eosim test` reports `0/0 passed` and exits 0 when a platform has no checks.

## Target state (v10.2.1)

- Both engine backends return non-pass on an unexpected timeout; the timeout-as-success unit test is inverted; the remaining success-assignment sites are audited (EI04, ADR-208 consequence).
- Receipts distinguish native exit status, execution completeness, expected versus unexpected timeout and the result classes pass, fail, blocked, not run, unsupported and cancelled (ADR-208 rule 2, EC06).
- Missing tool, substituted engine, dry-run and zero-check runs are recorded as not run or unsupported, never pass (ADR-208 rule 3; EC06 negative test "Skip, timeout, unavailable, incomplete, wrong profile never pass").
- Bench-device runs use a lease with cleanup (EB:B11 criterion 3).

## Gaps

| Gap | Evidence | Design reference | Tracked by |
| --- | --- | --- | --- |
| Engine-backend unexpected timeout counts as success for Renode and QEMU; a unit test locks it in (M04) | [`eosim/engine/backend.py`](../../eosim/engine/backend.py) (`RenodeEngine.run`, `QemuEngine.run`), [`tests/unit/test_backend_engines.py`](../../tests/unit/test_backend_engines.py) | ADR-208 rule 3; EI04 | EI04 ([EoSim#191](https://github.com/embeddedos-org/EoSim/issues/191)) |
| A missing declared engine leads to a different engine running (Renode to native in `eosim run`; Renode to QEMU in `get_engine`), and a zero-check `eosim test` exits 0; neither is recorded as not run | [`eosim/cli/main.py`](../../eosim/cli/main.py) (`_run_renode`, `test`), [`eosim/engine/backend.py`](../../eosim/engine/backend.py) (`get_engine`) | ADR-208 rule 3; EC06 negative test | EI04 ([EoSim#191](https://github.com/embeddedos-org/EoSim/issues/191)) (audit of success-assignment sites) |
| No bench-device lease or cleanup; MCP-launched sessions have no stop tool | [`eosim/integrations/hil_session.py`](../../eosim/integrations/hil_session.py), [`eosim/mcp/tools.py`](../../eosim/mcp/tools.py) | EB:B11 criterion 3 | EB:B11 ([EoSim#190](https://github.com/embeddedos-org/EoSim/issues/190)) |
