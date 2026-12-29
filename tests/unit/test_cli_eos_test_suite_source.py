# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Regression tests for #312: `eos test-suite --source` is used or refused, never replaced."""

import pytest
from click.testing import CliRunner

from eosim.cli.main import cli
from eosim.integrations import eos_runner
from eosim.integrations.eos_runner import EosTestSuite


@pytest.fixture
def tested(tmp_path, monkeypatch):
    """The trees the command tested. A valid ../eApps sits next to the cwd."""
    (tmp_path / "eApps" / "tests").mkdir(parents=True)
    (tmp_path / "work").mkdir()
    monkeypatch.chdir(tmp_path / "work")
    trees = []

    def fake_run(src):
        trees.append(src)
        return EosTestSuite(platform="eapps", total=1, passed=1)

    monkeypatch.setattr(eos_runner, "run_eosuite_tests", fake_run)
    return trees


def test_missing_source_is_refused_despite_a_valid_sibling(tested, tmp_path):
    missing = str(tmp_path / "typo")
    res = CliRunner().invoke(cli, ["eos", "test-suite", "--source", missing])
    assert res.exit_code == 1
    assert f"eApps source not found: {missing}" in res.output
    assert tested == []


def test_source_without_tests_directory_is_refused(tested, tmp_path):
    (tmp_path / "other").mkdir()
    res = CliRunner().invoke(cli, ["eos", "test-suite", "--source", str(tmp_path / "other")])
    assert res.exit_code == 1
    assert tested == []


def test_valid_source_is_the_tree_tested(tested, tmp_path):
    chosen = tmp_path / "mine"
    (chosen / "tests").mkdir(parents=True)
    res = CliRunner().invoke(cli, ["eos", "test-suite", "--source", str(chosen)])
    assert res.exit_code == 0
    assert tested == [str(chosen)]


def test_sibling_tree_is_still_the_default(tested, tmp_path):
    res = CliRunner().invoke(cli, ["eos", "test-suite"])
    assert res.exit_code == 0
    assert [(tmp_path / "work" / t).resolve() for t in tested] == [(tmp_path / "eApps").resolve()]
