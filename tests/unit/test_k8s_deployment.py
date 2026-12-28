# SPDX-License-Identifier: MIT
"""The Kubernetes Deployment must start the API server its probes talk to."""

from pathlib import Path

import yaml

from eosim.cli.main import api_server, cli

ROOT = Path(__file__).resolve().parents[2]


def _container():
    text = (ROOT / "enterprise/k8s/deployment.yaml").read_text(encoding="utf-8")
    deployment = next(d for d in yaml.safe_load_all(text) if d["kind"] == "Deployment")
    return deployment["spec"]["template"]["spec"]["containers"][0]


def test_container_arguments_select_the_api_command():
    container = _container()
    # `command` would replace the image's ENTRYPOINT ["eosim"].
    assert "command" not in container
    args = container.get("args") or ["--help"]  # the image's CMD
    name, command, rest = cli.resolve_command(cli.make_context("eosim", list(args)), list(args))
    assert command is api_server
    port = command.make_context(name, list(rest)).params["port"]
    assert port == container["livenessProbe"]["httpGet"]["port"]
