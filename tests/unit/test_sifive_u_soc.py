# SPDX-License-Identifier: MIT
"""sifive_u is the HiFive Unleashed: FU540 with U54 cores, as in QEMU."""

from pathlib import Path

from eosim.core.registry import PlatformRegistry

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = PlatformRegistry(str(ROOT / "eosim" / "platforms"))


def test_sifive_u_is_the_fu540_board():
    board = REGISTRY.get("sifive_u")
    assert board.qemu.machine == "sifive_u"
    assert board.qemu.cpu == "sifive-u54"
    assert "sifive_u" in [p.name for p in REGISTRY.search("FU540")]
    assert "sifive_u" not in [p.name for p in REGISTRY.search("FU740")]
