# SPDX-License-Identifier: MIT
"""bluemag-pi has SiFive E3 and E2 cores, which are 32-bit."""

from pathlib import Path

from click.testing import CliRunner

from eosim.cli.main import cli
from eosim.core.registry import PlatformRegistry

ROOT = Path(__file__).resolve().parents[2]
REGISTRY = PlatformRegistry(str(ROOT / "eosim" / "platforms"))


def test_bluemag_pi_runs_on_a_32_bit_machine():
    result = CliRunner().invoke(cli, ["run", "bluemag-pi", "--dry-run"])
    assert "qemu-system-riscv32" in result.output
    assert "sifive-e31" in result.output
    assert REGISTRY.get("bluemag-pi").arch == "riscv32"
