# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests for #304: s32z must declare the 32-bit arch of its Cortex-R52 CPU.

The S32Z2's real-time cores are Cortex-R52, an Armv8-R AArch32 core (QEMU
defines cortex-r52 without AArch64). s32z declared ``arch: arm64``, so the
QEMU binary chosen by arch was qemu-system-aarch64 and ``--arch arm`` did not
list it, unlike the repo's own cortex-r52 platform.
"""

from pathlib import Path

import pytest

from eosim.core.registry import PlatformRegistry
from eosim.engine.backend import QemuEngine

PLATFORMS = Path(__file__).resolve().parents[2] / "eosim" / "platforms"
AARCH32_ONLY_CPUS = {"cortex-r5", "cortex-r52"}


@pytest.fixture(scope="module")
def registry():
    return PlatformRegistry(str(PLATFORMS))


def test_s32z_arch_is_arm(registry):
    s32z = registry.get("s32z")
    assert s32z.qemu.cpu == "cortex-r52"
    assert s32z.arch == "arm"
    assert QemuEngine.ARCH_MAP[s32z.arch] == "qemu-system-arm"


def test_s32z_listed_under_arm_not_arm64(registry):
    assert "s32z" in [p.name for p in registry.filter(arch="arm")]
    assert "s32z" not in [p.name for p in registry.filter(arch="arm64")]


def test_aarch32_only_cpus_declare_arm(registry):
    wrong = sorted(
        (p.name, p.arch)
        for p in registry.all()
        if p.qemu.cpu in AARCH32_ONLY_CPUS and p.arch != "arm"
    )
    assert wrong == []
