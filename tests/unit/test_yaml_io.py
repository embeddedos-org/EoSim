# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""eosim.core.yaml_io: libyaml's parser, with safe_load's guarantees.

The registry, ``eosim list``, the API and the MCP tools parse every shipped
platform file through this module. It must stay a *safe* loader and must
produce exactly what ``yaml.safe_load`` did, or switching parsers would change
which platforms exist.
"""

from pathlib import Path

import pytest
import yaml

from eosim.core import yaml_io

PLATFORMS = Path(__file__).resolve().parents[2] / "eosim" / "platforms"


def test_uses_libyaml_when_pyyaml_has_it():
    if yaml.__with_libyaml__:
        assert yaml_io.SAFE_LOADER is yaml.CSafeLoader
    else:
        assert yaml_io.SAFE_LOADER is yaml.SafeLoader


@pytest.mark.parametrize(
    "doc",
    [
        "!!python/object/apply:os.system ['echo pwned']",
        "!!python/name:os.system",
        "x: !!python/object:collections.OrderedDict {}",
    ],
)
def test_refuses_python_tags(doc):
    with pytest.raises(yaml.YAMLError):
        yaml_io.safe_load(doc)


def test_empty_document_is_none_as_with_safe_load():
    assert yaml_io.safe_load("") is None


def test_every_shipped_yaml_file_parses_as_safe_load_did():
    files = sorted(PLATFORMS.rglob("*.yml"))
    assert len(files) > 100, "platform files not found"
    for path in files:
        text = path.read_text(encoding="utf-8")
        assert yaml_io.safe_load(text) == yaml.safe_load(text), path
