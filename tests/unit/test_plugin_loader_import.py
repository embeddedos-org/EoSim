# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""PluginLoader works in a program that has not imported importlib.util itself."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

PLUGIN = """
from eosim.plugins.base import PluginBase


class Hello(PluginBase):
    NAME = "hello"

    def on_load(self):
        pass
"""


def test_plugins_load_in_a_fresh_interpreter(tmp_path):
    (tmp_path / "hello.py").write_text(PLUGIN, encoding="utf-8")
    code = (
        f"import sys; sys.path.insert(0, {str(ROOT)!r})\n"
        "from eosim.plugins.loader import PluginLoader\n"
        f"loader = PluginLoader(plugin_dirs=[{str(tmp_path)!r}])\n"
        "loader.discover()\n"
        "print(sorted(loader.plugins))\n"
    )
    # -S: site-packages .pth files (an editable install, pytest) may import
    # importlib.util first, which hid the missing import.
    res = subprocess.run(
        [sys.executable, "-S", "-c", code], capture_output=True, text=True, timeout=60
    )
    assert res.stdout.strip() == "['hello']", res.stderr
