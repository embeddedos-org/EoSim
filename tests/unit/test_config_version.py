# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression test for #302: get_config() must report the package version.

PLATFORM_VERSION was hard-coded to 3.0.1 while pyproject.toml and
eosim.__version__ said 3.1.0. tests/unit/test_version.py already ties
eosim.__version__ to pyproject.toml, so comparing with eosim.__version__ here
ties the config to the release too.
"""

import eosim
from eosim.config.production import PLATFORM_VERSION, get_config


def test_get_config_reports_package_version():
    assert get_config()["platform"]["version"] == eosim.__version__


def test_platform_version_constant_matches_package():
    assert PLATFORM_VERSION == eosim.__version__
