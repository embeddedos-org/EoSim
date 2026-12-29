# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""eosim.config.production: local overrides apply only when EOSIM_ENV=development."""

import json
import os
import subprocess
import sys

import pytest

CODE = "import json; from eosim.config import get_config; print(json.dumps(get_config()))"
ENDPOINTS = ("api_base", "ws_base", "auth_url", "metrics_url")


def endpoints(env):
    clean = {k: v for k, v in os.environ.items() if not k.startswith("EOSIM_")}
    if env is not None:
        clean["EOSIM_ENV"] = env
    out = subprocess.run(
        [sys.executable, "-c", CODE], env=clean, capture_output=True, text=True, check=True
    ).stdout
    config = json.loads(out)
    return [config[key] for key in ENDPOINTS]


@pytest.mark.parametrize("env", ["", "prod", "staging"])
def test_any_other_value_uses_the_production_endpoints(env):
    assert endpoints(env) == endpoints(None)


def test_development_uses_the_local_endpoints():
    assert endpoints("development") == [
        "http://localhost:8080",
        "ws://localhost:8080",
        "http://localhost:8080/auth",
        "http://localhost:8080/metrics",
    ]
