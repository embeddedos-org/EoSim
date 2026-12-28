# SPDX-License-Identifier: MIT
"""The native engine does not allocate a platform's full memory_mb on the host."""

import pytest

import eosim.engine.native as native
from eosim.core.platform import Platform, RuntimeConfig
from eosim.engine.backend import EoSimEngine


@pytest.mark.parametrize("memory_mb, allocated", [(65536, 64), (512, 64), (64, 64), (16, 16)])
def test_allocated_ram(monkeypatch, memory_mb, allocated):
    asked = []

    class RecordingVM(native.VirtualMachine):
        def __init__(self, name, arch, ram_mb):
            asked.append(ram_mb)
            super().__init__(name=name, arch=arch, ram_mb=1)  # keep the test itself small

    monkeypatch.setattr(native, "VirtualMachine", RecordingVM)
    plat = Platform(name="server", arch="arm64", runtime=RuntimeConfig(memory_mb=memory_mb))
    EoSimEngine.run(plat, timeout=5)
    assert asked == [allocated]
