# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests for #294: an abstract helper base must not stop a plugin file loading."""

import textwrap

from eosim.plugins.loader import PluginLoader

PLUGIN_FILE = textwrap.dedent(
    """
    from abc import abstractmethod

    from eosim.plugins.base import PluginBase


    class AbstractSensorPlugin(PluginBase):
        \"\"\"Shared helper base; not meant to be loaded.\"\"\"

        @abstractmethod
        def sample(self): ...


    class ThermalPlugin(AbstractSensorPlugin):
        NAME = "thermal"

        def on_load(self):
            pass

        def sample(self):
            return 25.0
    """
)


def test_concrete_plugin_next_to_abstract_base_loads(tmp_path):
    (tmp_path / "vendor_plugins.py").write_text(PLUGIN_FILE, encoding="utf-8")
    loader = PluginLoader([str(tmp_path)])
    loader.discover()

    assert sorted(loader.plugins) == ["thermal"]
    assert loader.get_plugin("thermal").sample() == 25.0


def test_plain_plugin_file_still_loads(tmp_path):
    """Guard: a file with one concrete plugin loads (also true before the fix)."""
    (tmp_path / "simple.py").write_text(
        textwrap.dedent(
            """
            from eosim.plugins.base import PluginBase


            class SimplePlugin(PluginBase):
                NAME = "simple"

                def on_load(self):
                    pass
            """
        ),
        encoding="utf-8",
    )
    loader = PluginLoader([str(tmp_path)])
    loader.discover()
    assert sorted(loader.plugins) == ["simple"]
