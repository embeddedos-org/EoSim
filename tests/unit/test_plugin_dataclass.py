# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests for #295: a plugin module that defines a dataclass must load."""

import json
import sys
import textwrap

import pytest

from eosim.plugins.loader import PluginLoader

DATACLASS_PLUGIN = textwrap.dedent(
    """
    from __future__ import annotations

    from dataclasses import dataclass

    from eosim.plugins.base import PluginBase


    @dataclass
    class Sample:
        value: float = 0.0


    class LoggerPlugin(PluginBase):
        NAME = "logger"

        def on_load(self):
            pass

        def sample(self):
            return Sample(1.5)
    """
)

SIMPLE_PLUGIN = textwrap.dedent(
    """
    from eosim.plugins.base import PluginBase


    class JsonPlugin(PluginBase):
        NAME = "json_plugin"

        def on_load(self):
            pass
    """
)


@pytest.fixture(autouse=True)
def _forget_plugin_modules():
    before = set(sys.modules)
    yield
    for name in set(sys.modules) - before:
        if name.startswith("eosim_plugin_"):
            del sys.modules[name]


def _discover(directory):
    loader = PluginLoader([str(directory)])
    loader.discover()
    return loader


def test_dataclass_plugin_module_loads(tmp_path):
    (tmp_path / "logger_plugin.py").write_text(DATACLASS_PLUGIN, encoding="utf-8")
    loader = _discover(tmp_path)

    assert sorted(loader.plugins) == ["logger"]
    assert loader.get_plugin("logger").sample().value == 1.5


def test_failed_plugin_module_is_not_left_registered(tmp_path):
    """Guard: a plugin file that raises is not left in sys.modules (also true
    before the fix, which registered nothing)."""
    (tmp_path / "broken.py").write_text("raise RuntimeError('boom')\n", encoding="utf-8")
    loader = _discover(tmp_path)

    assert loader.plugins == {}
    assert not [name for name in sys.modules if name.startswith("eosim_plugin_broken")]


def test_plugin_file_does_not_shadow_a_real_module(tmp_path):
    """Guard: a plugin file named json.py loads without replacing the json
    module (also true before the fix, which registered nothing)."""
    (tmp_path / "json.py").write_text(SIMPLE_PLUGIN, encoding="utf-8")
    loader = _discover(tmp_path)

    assert sorted(loader.plugins) == ["json_plugin"]
    assert sys.modules["json"] is json
