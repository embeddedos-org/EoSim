# SPDX-License-Identifier: MIT
"""docker-compose.yml must agree with the Dockerfile and the repository.

Docker is not available in the unit test run, so these check the inputs that
`docker compose build` and `up` depend on.
"""

import re
from pathlib import Path

import pytest
import yaml

from eosim.cli.main import cli

ROOT = Path(__file__).resolve().parents[2]
SERVICES = yaml.safe_load((ROOT / "docker-compose.yml").read_text(encoding="utf-8"))["services"]


@pytest.mark.parametrize("name", SERVICES)
def test_build_target_is_a_stage_of_the_dockerfile(name):
    stages = re.findall(
        r"^FROM\s+\S+\s+AS\s+(\S+)", (ROOT / "Dockerfile").read_text(encoding="utf-8"), re.M | re.I
    )
    build = SERVICES[name]["build"]
    target = build.get("target") if isinstance(build, dict) else None
    assert target is None or target in stages


@pytest.mark.parametrize("name", SERVICES)
def test_bind_mounts_exist_in_the_repository(name):
    for volume in SERVICES[name].get("volumes", []):
        source = volume.split(":")[0]
        if source.startswith("."):
            assert (ROOT / source).exists(), f"{name} mounts {source}"


def test_the_api_service_runs_the_api_command():
    assert "entrypoint" not in SERVICES["api"]  # the image's own: eosim
    assert SERVICES["api"]["command"] == ["api"]
    assert "api" in cli.commands
