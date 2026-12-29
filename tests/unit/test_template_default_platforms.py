# SPDX-License-Identifier: MIT
"""Every product template names a platform that EoSim has."""
from eosim.cli import main as cli_main
from eosim.core.registry import PlatformRegistry
from eosim.gui.product_templates import PRODUCT_CATALOG
from eosim.gui.tk_app import find_product_for_platform


def test_default_platforms_exist():
    known = {p.name for p in PlatformRegistry(str(cli_main.PLATFORMS_DIR)).all()}
    missing = {
        key: tpl.default_platform
        for key, tpl in PRODUCT_CATALOG.items()
        if tpl.default_platform not in known
    }
    assert missing == {}


def test_gui_finds_a_product_for_the_x86_64_platform():
    product = find_product_for_platform("x86_64-linux")
    assert product is not None
    assert PRODUCT_CATALOG[product].arch == "x86_64"
