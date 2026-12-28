# SPDX-License-Identifier: MIT
"""A configured kernel or initrd that does not exist is an error, not an empty boot."""

import subprocess
from unittest.mock import MagicMock

import pytest

from eosim.core.platform import BootConfig, Platform, QemuConfig
from eosim.engine import backend
from eosim.engine.backend import QemuEngine, QemuLiveEngine


@pytest.fixture
def launched(monkeypatch):
    """QEMU is installed and, as with an empty machine, never exits."""
    run = MagicMock(side_effect=subprocess.TimeoutExpired(cmd="qemu", timeout=1))
    popen = MagicMock(side_effect=OSError("not launched in this test"))
    monkeypatch.setattr(backend.shutil, "which", lambda name: "/usr/bin/" + name)
    monkeypatch.setattr(backend.subprocess, "run", run)
    monkeypatch.setattr(backend.subprocess, "Popen", popen)
    return lambda: run.call_args or popen.call_args


@pytest.mark.parametrize("engine", [QemuEngine, QemuLiveEngine])
@pytest.mark.parametrize("missing", ["kernel", "initrd"])
def test_missing_image_is_reported_and_nothing_runs(tmp_path, launched, engine, missing):
    boot = BootConfig(kernel="Image", initrd="initrd.img")
    for kind in {"kernel", "initrd"} - {missing}:
        (tmp_path / getattr(boot, kind)).write_bytes(b"x")
    plat = Platform(
        name="board", arch="arm64", source_dir=str(tmp_path), qemu=QemuConfig(), boot=boot
    )
    res = engine().run(plat)
    assert (res.success, launched()) == (False, None)
    assert f"{missing} not found: {tmp_path / getattr(boot, missing)}" in res.stderr


def test_a_platform_without_images_still_runs(tmp_path, launched):
    res = QemuEngine.run(Platform(name="board", arch="arm64", source_dir=str(tmp_path)))
    assert res.success is True
    assert "-kernel" not in launched().args[0]
