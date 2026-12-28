# SPDX-License-Identifier: MIT
"""A case directory given relative to the caller must reach the solver (#352)."""

import os
import subprocess

import eosim.integrations.openfoam as of


def test_relative_case_dir_is_resolved_once(tmp_path, monkeypatch):
    case = tmp_path / "cavity"
    (case / "system").mkdir(parents=True)
    (case / "constant").mkdir()
    for name in ("controlDict", "fvSchemes", "fvSolution"):
        (case / "system" / name).touch()
    seen = []

    def solver(cmd, **kw):
        # What a solver does: resolve -case against its own working directory.
        seen.append(os.path.join(kw["cwd"], cmd[cmd.index("-case") + 1]))
        return subprocess.CompletedProcess(cmd, 0, "End\n", "")

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(of.shutil, "which", lambda name: "/opt/openfoam/" + name)
    monkeypatch.setattr(of.subprocess, "run", solver)

    result = of.OpenFOAMRunner(case_dir="cavity").run()

    assert os.path.isdir(os.path.join(tmp_path, seen[0]))
    assert os.path.samefile(os.path.join(tmp_path, seen[0]), case)
    assert result["success"] is True
    assert result["case_dir"] == "cavity"
