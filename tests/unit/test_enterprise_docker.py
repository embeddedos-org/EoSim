# SPDX-License-Identifier: MIT
"""The enterprise image's build inputs must exist and its command must serve.

Docker is not available in the unit test run, so these resolve what the build
reads from the repository.
"""

import json
import re
import shlex
from pathlib import Path

import yaml

from eosim.cli.main import cli

ROOT = Path(__file__).resolve().parents[2]
DOCKER = ROOT / "enterprise" / "docker"
DOCKERFILE = (DOCKER / "Dockerfile").read_text(encoding="utf-8")


def _context():
    compose = yaml.safe_load((DOCKER / "docker-compose.yml").read_text(encoding="utf-8"))
    build = compose["services"]["eosim"]["build"]
    if isinstance(build, str):
        return (DOCKER / build).resolve(), "Dockerfile"
    context = (DOCKER / build["context"]).resolve()
    return context, build.get("dockerfile", "Dockerfile")


def _copied():
    copies = [shlex.split(x)[1:-1] for x in DOCKERFILE.splitlines() if x.startswith("COPY ")]
    return [src for sources in copies for src in sources]


def test_copy_sources_exist_in_the_compose_build_context():
    context, dockerfile = _context()
    assert (context / dockerfile).is_file()
    missing = [s for s in _copied() if "*" not in s and not (context / s).exists()]
    assert missing == []


def test_the_command_is_the_api_server():
    argv = json.loads(re.search(r"^CMD (\[.*)$", DOCKERFILE, re.M)[1])
    assert argv == ["eosim", "api"]
    assert "api" in cli.commands
