# SPDX-License-Identifier: MIT
"""esp-mosaico carries an ESP32-S31, a 32-bit RISC-V chip."""

from pathlib import Path

from eosim.core.registry import PlatformRegistry

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = PlatformRegistry(str(ROOT / "eosim" / "platforms"))


def test_esp_mosaico_is_riscv32():
    assert REGISTRY.get("esp-mosaico").soc == "ESP32-S31"
    assert "esp-mosaico" in [p.name for p in REGISTRY.filter(arch="riscv32")]
    assert "esp-mosaico" not in [p.name for p in REGISTRY.filter(arch="xtensa")]
