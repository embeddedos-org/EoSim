# SPDX-License-Identifier: MIT
"""Texas Instruments, Raspberry Pi and AMD/Xilinx boards have one vendor name each.

`eosim list --vendor` compares the whole vendor name, and `list --group-by
vendor` and `stats` group by it. While the boards of these vendors were filed
under several names, each name showed only a part of them.
"""

import json

import pytest
from click.testing import CliRunner

from eosim.cli.main import PLATFORMS_DIR, cli
from eosim.core.platform import Platform
from eosim.core.registry import PlatformRegistry

# Vendor name -> other name that was in use, and boards that belong together.
VENDORS = {
    "Texas Instruments": (
        "TI",
        {
            "am62x",
            "am64x",
            "beaglebone",
            "cc2652",
            "cc3220",
            "cortex-r5",
            "msp430",
            "omap-l138",
            "tda4vm",
            "ti-msp432",
            "ti-tda4vm",
            "ti-tms570",
            "tms320",
        },
    ),
    # The four boards that were filed under Broadcom are here as well.
    "Raspberry Pi": (
        "RPi",
        {"raspi-zero2w", "raspi2b", "raspi3", "raspi4", "raspi5", "rp2040"},
    ),
    "AMD/Xilinx": (
        "Xilinx",
        {"microblaze", "xilinx-versal", "xilinx-versal-auto", "xilinx-zynq7020"},
    ),
}


def _run(*args):
    result = CliRunner().invoke(cli, list(args))
    assert result.exit_code == 0, result.output
    return result.output


def _listed(vendor):
    boards = json.loads(_run("list", "--vendor", vendor, "--format", "json"))
    return sorted(p["name"] for p in boards)


@pytest.mark.parametrize("vendor", sorted(VENDORS))
def test_list_vendor_shows_every_board_of_the_vendor(vendor):
    assert _listed(vendor) == sorted(VENDORS[vendor][1])


@pytest.mark.parametrize(
    "old, vendor",
    [
        ("TI", "Texas Instruments"),
        ("rpi", "Raspberry Pi"),
        ("Broadcom", "Raspberry Pi"),
        ("Xilinx", "AMD/Xilinx"),
    ],
)
def test_old_vendor_name_still_works_as_a_filter(old, vendor):
    assert _listed(old) == sorted(VENDORS[vendor][1])


def test_a_board_that_has_the_old_name_wins_over_the_alias():
    registry = PlatformRegistry.from_dict(
        {
            "chip": Platform(name="chip", vendor="Broadcom"),
            "pi": Platform(name="pi", vendor="Raspberry Pi"),
        }
    )
    assert [p.name for p in registry.filter(vendor="broadcom")] == ["chip"]


@pytest.mark.parametrize("vendor", sorted(VENDORS))
def test_group_by_vendor_has_one_group_per_vendor(vendor):
    output = _run("list", "--group-by", "vendor")
    assert f"[vendor: {vendor}]" in output
    assert f"[vendor: {VENDORS[vendor][0]}]" not in output
    groups = PlatformRegistry(str(PLATFORMS_DIR)).group_by("vendor")
    boards = VENDORS[vendor][1]
    assert {p.name for p in groups[vendor]} == boards
    assert {v for v, group in groups.items() if boards & {p.name for p in group}} == {vendor}


def test_search_by_vendor_name_finds_the_pico():
    output = _run("search", "raspberry pi")
    names = {p.name for p in PlatformRegistry(str(PLATFORMS_DIR)).all()}
    found = {word for line in output.splitlines() for word in line.split()[:1]}
    assert found & names == VENDORS["Raspberry Pi"][1]


def test_vendor_names_differ_by_more_than_case_or_spaces():
    vendors = PlatformRegistry(str(PLATFORMS_DIR)).vendors()
    assert len({"".join(v.lower().split()) for v in vendors}) == len(vendors)
