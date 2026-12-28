# SPDX-License-Identifier: MIT
"""A checkout is a repo whether its .git is a directory or a file."""

import os

import pytest

from eosim.integrations.ecosystem import find_repos


@pytest.fixture
def workspace(tmp_path):
    (tmp_path / "eBoot" / ".git").mkdir(parents=True)
    (tmp_path / "eos").mkdir()
    (tmp_path / "eos" / ".git").write_text("gitdir: ../.git/modules/eos\n", encoding="utf-8")
    (tmp_path / "notes").mkdir()
    return tmp_path


def test_submodules_are_found_next_to_clones(workspace):
    assert set(find_repos(str(workspace))) == {"eBoot", "eos"}


def test_the_default_workspace_is_recognised_by_an_eos_submodule(workspace, monkeypatch):
    monkeypatch.delenv("EOS_WORKSPACE", raising=False)
    monkeypatch.chdir(workspace)
    assert find_repos() == {
        "eBoot": os.path.join(os.getcwd(), "eBoot"),
        "eos": os.path.join(os.getcwd(), "eos"),
    }
