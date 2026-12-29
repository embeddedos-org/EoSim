# SPDX-License-Identifier: MIT
"""The wheel's package-data covers the files that EoSim reads at run time."""
from pathlib import Path

import pytest

tomllib = pytest.importorskip("tomllib")  # Python 3.11+

ROOT = Path(__file__).resolve().parents[2]


def packaged_files():
    """Files that setuptools adds to the wheel for [tool.setuptools.package-data]."""
    config = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    found = set()
    for package, patterns in config["tool"]["setuptools"]["package-data"].items():
        folder = ROOT.joinpath(*package.split("."))
        for pattern in patterns:
            found.update(folder.glob(pattern))
    return found


def test_every_locale_is_packaged():
    locales = set((ROOT / "eosim" / "i18n" / "locales").glob("*.json"))
    assert len(locales) == 10
    assert locales <= packaged_files()


def test_type_marker_is_packaged():
    assert ROOT / "eosim" / "py.typed" in packaged_files()


def test_platform_definitions_are_still_packaged():
    assert ROOT / "eosim" / "platforms" / "stm32f4" / "platform.yml" in packaged_files()
