# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests for #318: eosim.api.server:app is an app, or its import fails."""

import os
import subprocess
import sys

import pytest

pytest.importorskip("fastapi")


def import_server(code, **env):
    return subprocess.run(
        [sys.executable, "-c", code],
        env={**os.environ, **env},
        capture_output=True,
        text=True,
        timeout=60,
    )


@pytest.mark.parametrize("name", ["EOSIM_PORT", "EOSIM_WORKERS"])
def test_server_settings_cannot_break_the_asgi_app(name):
    res = import_server("import eosim.api.server as s; print(type(s.app).__name__)", **{name: "abc"})
    assert res.returncode == 0, res.stderr
    assert res.stdout.strip() == "FastAPI"


def test_a_failure_to_build_the_app_surfaces_at_import():
    code = (
        "import eosim.api.routes as r\n"
        "def broken(app, server): raise ValueError('route table is broken')\n"
        "r.register_routes = broken\n"
        "import eosim.api.server\n"
    )
    res = import_server(code)
    assert res.returncode != 0
    assert "route table is broken" in res.stderr


def test_missing_fastapi_still_leaves_the_module_importable():
    code = (
        "import sys; sys.modules['fastapi'] = None\n"
        "import eosim.api.server as s; print(s.app)\n"
    )
    res = import_server(code)
    assert res.returncode == 0, res.stderr
    assert res.stdout.strip() == "None"
