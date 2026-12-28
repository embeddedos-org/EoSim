# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""EoSimAPIServer(workers=N).run() must give uvicorn something N processes can import."""

import runpy

import pytest

pytest.importorskip("fastapi")
uvicorn = pytest.importorskip("uvicorn")

from uvicorn.importer import import_from_string  # noqa: E402

from eosim.api.server import EoSimAPIServer  # noqa: E402


@pytest.fixture
def started(monkeypatch):
    calls = []
    monkeypatch.setattr(uvicorn, "run", lambda app, **kw: calls.append((app, kw)))
    return calls


def test_several_workers_get_an_import_string(started):
    EoSimAPIServer(workers=3).run()
    [(app, kwargs)] = started
    assert kwargs["workers"] == 3
    assert isinstance(app, str), "uvicorn exits when workers > 1 and app is an object"
    assert any(r.path == "/api/v1/health" for r in import_from_string(app).routes)


def test_one_worker_serves_this_servers_own_app(started):
    server = EoSimAPIServer()
    server.add_simulation("sim-a", object())
    server.run()
    [(app, kwargs)] = started
    assert app is server.app
    assert kwargs["workers"] == 1


def test_simulations_that_workers_would_not_have_are_refused(started):
    server = EoSimAPIServer(workers=2)
    server.add_simulation("sim-a", object())
    with pytest.raises(ValueError, match="workers=1"):
        server.run()
    assert started == []


@pytest.mark.filterwarnings("ignore::RuntimeWarning")
def test_module_command_reads_eosim_workers(started, monkeypatch):
    monkeypatch.setenv("EOSIM_WORKERS", "2")
    runpy.run_module("eosim.api.server", run_name="__main__")
    assert started[0][1]["workers"] == 2
