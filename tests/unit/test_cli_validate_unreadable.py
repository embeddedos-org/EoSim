# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""`eosim validate` reports a config it cannot parse instead of raising."""

import pytest
from click.testing import CliRunner

import eosim.cli.main as cli_main

UNREADABLE = [b'name: x\nvendor: "unclosed\n', b"name: \xff\xfe\n"]


@pytest.mark.parametrize("content", UNREADABLE, ids=["bad-yaml", "not-utf8"])
def test_unparseable_file_is_an_error_not_a_traceback(tmp_path, content):
    bad = tmp_path / "platform.yml"
    bad.write_bytes(content)
    res = CliRunner().invoke(cli_main.cli, ["validate", str(bad)])
    assert isinstance(res.exception, SystemExit), repr(res.exception)
    assert res.exit_code == 1
    assert res.output.startswith("ERROR: ")


def test_directory_is_an_error_not_a_traceback(tmp_path):
    res = CliRunner().invoke(cli_main.cli, ["validate", str(tmp_path)])
    assert isinstance(res.exception, SystemExit), repr(res.exception)
    assert res.output.startswith("ERROR: cannot read file")


def test_all_counts_the_broken_file_and_checks_the_rest(tmp_path, monkeypatch):
    for name, content in (("a-broken", UNREADABLE[0]), ("b-good", b"name: b\narch: arm\nengine: qemu\n")):
        (tmp_path / name).mkdir()
        (tmp_path / name / "platform.yml").write_bytes(content)
    monkeypatch.setattr(cli_main, "PLATFORMS_DIR", tmp_path)
    res = CliRunner().invoke(cli_main.cli, ["validate", "--all"])
    assert "FAILED: a-broken" in res.output
    assert "Validated: 1 passed, 1 failed" in res.output
    assert res.exit_code == 1
