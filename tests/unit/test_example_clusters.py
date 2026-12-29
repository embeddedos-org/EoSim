# SPDX-License-Identifier: MIT
"""Every shipped cluster example must pass Cluster.validate."""

from pathlib import Path

import pytest

from eosim.core.cluster import Cluster
from eosim.core.registry import PlatformRegistry

ROOT = Path(__file__).resolve().parents[2]
KNOWN = {p.name: p for p in PlatformRegistry(str(ROOT / "eosim" / "platforms")).all()}
EXAMPLES = sorted((ROOT / "examples" / "cluster-demo").glob("*.yml"))


def test_examples_are_found():
    assert len(EXAMPLES) >= 2


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_example_validates(path):
    assert Cluster.from_yaml(str(path)).validate(KNOWN) == []
