# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests for #296: Cluster.validate must check link endpoints."""

import os
import shutil

from eosim.core.cluster import Cluster, ClusterNode

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EXAMPLE = os.path.join(REPO, "examples", "cluster-demo", "cluster.yml")
KNOWN = {"arm64-linux": None, "arm-mcu": None}


def _two_nodes(links):
    return Cluster(
        name="t",
        nodes=[
            ClusterNode(name="a", platform="arm-mcu"),
            ClusterNode(name="b", platform="arm-mcu"),
        ],
        links=links,
    )


def test_shipped_example_validates_clean():
    """Guard: the shipped example has only defined endpoints and must stay valid."""
    assert Cluster.from_yaml(EXAMPLE).validate(KNOWN) == []


def test_link_to_undefined_node_is_reported(tmp_path):
    cfg = tmp_path / "cluster.yml"
    shutil.copyfile(EXAMPLE, cfg)
    cfg.write_text(
        cfg.read_text(encoding="utf-8").replace("to: sensor-2", "to: sensor-9"), encoding="utf-8"
    )
    errors = Cluster.from_yaml(str(cfg)).validate(KNOWN)
    assert errors == ["unknown link endpoint: sensor-9"]


def test_link_from_undefined_node_is_reported():
    errors = _two_nodes([{"type": "uart", "from": "ghost", "to": "b"}]).validate(KNOWN)
    assert errors == ["unknown link endpoint: ghost"]


def test_link_missing_endpoint_is_reported():
    errors = _two_nodes([{"type": "uart", "from": "a"}]).validate(KNOWN)
    assert errors == ["unknown link endpoint: None"]


def test_non_mapping_link_is_reported_not_raised():
    errors = _two_nodes(["a-b"]).validate(KNOWN)
    assert errors == ["link must be a mapping: 'a-b'"]


def test_valid_links_between_defined_nodes():
    """Guard: links between defined nodes produce no errors."""
    assert _two_nodes([{"type": "uart", "from": "a", "to": "b"}]).validate(KNOWN) == []
