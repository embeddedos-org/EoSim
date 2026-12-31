# SPDX-License-Identifier: MIT
"""Replicas on several nodes cannot share a volume that one node can attach."""

from pathlib import Path

import yaml

MANIFEST = Path(__file__).resolve().parents[2] / "enterprise" / "k8s" / "deployment.yaml"


def test_replicated_pods_use_no_single_node_claim():
    objects = list(yaml.safe_load_all(MANIFEST.read_text(encoding="utf-8")))
    single_node = {
        o["metadata"]["name"]
        for o in objects
        if o["kind"] == "PersistentVolumeClaim" and "ReadWriteMany" not in o["spec"]["accessModes"]
    }
    spec = next(o["spec"] for o in objects if o["kind"] == "Deployment")
    assert spec["replicas"] > 1
    volumes = spec["template"]["spec"]["volumes"]
    claims = {
        v["persistentVolumeClaim"]["claimName"] for v in volumes if "persistentVolumeClaim" in v
    }
    assert claims & single_node == set()
