# SPDX-License-Identifier: MIT
"""``qemu.extra_args`` in platform.yml may be a string or a list."""

import subprocess
from unittest.mock import MagicMock

import pytest

from eosim.core.platform import Platform
from eosim.engine import backend
from eosim.engine.backend import QemuEngine, QemuLiveEngine

FORMS = [
    ('"-smp 2"', ["-smp", "2"]),
    ("\"-append 'quiet splash'\"", ["-append", "quiet splash"]),
    ('["-smp", "2"]', ["-smp", "2"]),
    ("[-smp, 2]", ["-smp", "2"]),
    ('""', []),
    ("[]", []),
]


def load(tmp_path, extra_args):
    yml = tmp_path / "platform.yml"
    yml.write_text(
        "name: t\narch: arm\nengine: qemu\nqemu:\n  machine: virt\n"
        f"  start_paused: true\n  extra_args: {extra_args}\n"
    )
    return Platform.from_yaml(str(yml))


@pytest.fixture(autouse=True)
def installed(monkeypatch):
    monkeypatch.setattr(backend.shutil, "which", lambda name: "/usr/bin/" + name)


@pytest.mark.parametrize("extra_args, expected", FORMS)
def test_qemu_engine(tmp_path, monkeypatch, extra_args, expected):
    done = subprocess.CompletedProcess(args=[], returncode=0, stdout="", stderr="")
    run = MagicMock(return_value=done)
    monkeypatch.setattr(backend.subprocess, "run", run)
    QemuEngine.run(load(tmp_path, extra_args))
    cmd = run.call_args.args[0]
    assert cmd[cmd.index("stdio") + 1 :] == expected


@pytest.mark.parametrize("extra_args, expected", FORMS)
def test_qemu_live_engine(tmp_path, monkeypatch, extra_args, expected):
    popen = MagicMock(side_effect=OSError("not launched in this test"))
    monkeypatch.setattr(backend.subprocess, "Popen", popen)
    QemuLiveEngine().run(load(tmp_path, extra_args))
    cmd = popen.call_args.args[0]
    assert cmd[cmd.index("-S") + 1 :] == expected
