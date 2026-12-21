# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""CryptoEngine's hash register is the same in every run (#280)."""

import os
import subprocess
import sys
from pathlib import Path

from eosim.engine.native.peripherals.composites import CryptoEngine

REPO_ROOT = Path(__file__).resolve().parents[2]

_READ_HASH = (
    "from eosim.engine.native.peripherals.composites import CryptoEngine\n"
    "c = CryptoEngine(); c.compute_hash(b'firmware-image'); print(c.read_reg(0x08))\n"
)


def _hash_register_with_seed(seed):
    env = dict(os.environ, PYTHONHASHSEED=seed)
    out = subprocess.run(
        [sys.executable, "-c", _READ_HASH],
        env=env,
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return int(out.stdout.strip())


def test_hash_register_does_not_depend_on_pythonhashseed():
    values = {_hash_register_with_seed(seed) for seed in ("1", "2", "3")}
    assert len(values) == 1


def test_hash_register_matches_sha256_prefix():
    c = CryptoEngine()
    c.compute_hash(b"firmware-image")
    assert c.read_reg(0x08) == 0xEC4D577E  # SHA-256(b"firmware-image")[:4]
    c.compute_hash(b"")
    assert c.read_reg(0x08) == 0xE3B0C442  # SHA-256(b"")[:4]


def test_hash_register_fits_32_bits_and_sets_ready():
    """Guard: register stays 32-bit and the ready flag is set (passes before and after the fix)."""
    c = CryptoEngine()
    c.compute_hash(b"\xff" * 1024)
    assert 0 <= c.read_reg(0x08) <= 0xFFFFFFFF
    assert c.read_reg(0x00) & 0b10
