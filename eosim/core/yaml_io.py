# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""One YAML loader for every file EoSim reads.

``yaml.safe_load`` always uses PyYAML's pure-Python parser, even when PyYAML
was built against libyaml. Loading the platform registry parses every
``platform.yml`` the package ships, and that parse was most of the time
``eosim list``, the API's ``/platforms`` and the MCP ``list_platforms`` tool
spent: 68 ms for the 213 YAML files under ``eosim/platforms`` with
``SafeLoader``, 12 ms with ``CSafeLoader``, and identical results for all 213.

``CSafeLoader`` resolves the same safe tag set as ``SafeLoader``; it is used
when PyYAML has libyaml and ``SafeLoader`` otherwise. libyaml's scanner is more
lenient on some malformed input (``a:<TAB>1`` loads instead of raising), which
the shipped files never rely on: a test compares every one of them. Every call site goes
through here so that two commands never parse the same file differently.
"""

import yaml

SAFE_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


def safe_load(stream):
    """``yaml.safe_load``, with libyaml's parser when PyYAML has it."""
    return yaml.load(stream, Loader=SAFE_LOADER)
