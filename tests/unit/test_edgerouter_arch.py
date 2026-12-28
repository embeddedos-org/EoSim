# SPDX-License-Identifier: MIT
"""The EdgeRouter's Cavium Octeon runs big-endian: mips, not mipsel."""

from pathlib import Path

from eosim.core.registry import PlatformRegistry

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = PlatformRegistry(str(ROOT / "eosim" / "platforms"))


def test_edgerouter_is_big_endian_mips():
    assert REGISTRY.get("ubiquiti-edgerouter").soc == "Cavium Octeon"
    assert "ubiquiti-edgerouter" in [p.name for p in REGISTRY.filter(arch="mips")]
    assert "ubiquiti-edgerouter" not in [p.name for p in REGISTRY.filter(arch="mipsel")]
