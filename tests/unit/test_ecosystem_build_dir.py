# SPDX-License-Identifier: MIT
"""Components with the same directory name need separate CMake trees (#359)."""

import os

from eosim.integrations.ecosystem import _build_dir_for


def test_same_named_components_do_not_share_a_build_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("EOSIM_BUILD_ROOT", str(tmp_path / "cache"))
    dirs = [
        _build_dir_for(str(tmp_path / repo / "firmware")) for repo in ("eos-drone", "eos-health")
    ]
    assert dirs[0] != dirs[1]
    assert all(os.path.isdir(d) for d in dirs)
    assert all(os.path.basename(d).startswith("firmware-") for d in dirs)


def test_the_same_component_keeps_its_build_dir(tmp_path, monkeypatch):
    """A second run must reuse the tree, or every sweep is a full rebuild."""
    monkeypatch.setenv("EOSIM_BUILD_ROOT", str(tmp_path / "cache"))
    repo = tmp_path / "eos"
    repo.mkdir()
    monkeypatch.chdir(tmp_path)
    assert _build_dir_for("eos") == _build_dir_for(os.path.join(os.getcwd(), "eos"))
