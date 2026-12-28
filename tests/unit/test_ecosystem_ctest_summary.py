# SPDX-License-Identifier: MIT
"""ctest's summary line, in the wording of CMake 3 and CMake 4 (#361)."""

import pytest

from eosim.integrations.ecosystem import _parse_ctest


@pytest.mark.parametrize(
    "line, counts",
    [
        ("100% tests passed out of 2", (2, 0, 2)),
        ("100% tests passed, 0 tests failed out of 2", (2, 0, 2)),
        ("50% tests passed, 1 tests failed out of 2", (1, 1, 2)),
        ("No tests were found!!!", None),
    ],
)
def test_summary_line(line, counts):
    assert _parse_ctest("Test project /b\n\n" + line + "\n\nTotal Test time = 0.01 sec\n") == counts
