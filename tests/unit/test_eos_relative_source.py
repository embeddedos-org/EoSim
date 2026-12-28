# SPDX-License-Identifier: MIT
"""`eosim eos test --source <relative path>` must find the tests it built (#353)."""

import os
import subprocess

import pytest

from eosim.integrations import eos_runner as er


@pytest.mark.parametrize("args", [("eos",), ("eos", os.path.join("eos", "eosim-build"))])
def test_tests_of_a_relative_source_are_found(tmp_path, monkeypatch, args):
    build = tmp_path / "eos" / "eosim-build"
    build.mkdir(parents=True)
    (build / "test_kernel").write_text("#!/bin/sh\n")
    (build / "test_kernel").chmod(0o755)

    def run(cmd, cwd, **kw):
        # POSIX resolves the program after changing to cwd.
        if not os.path.isfile(os.path.join(cwd, cmd[0])):
            raise FileNotFoundError(2, "No such file or directory", cmd[0])
        return subprocess.CompletedProcess(cmd, 0, "ok", "")

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(er, "build_eos", lambda s, b, tests: (True, ""))
    monkeypatch.setattr(er.subprocess, "run", run)

    suite = er.run_eos_tests(*args)

    assert [(r.name, r.passed) for r in suite.results] == [("build", True), ("test_kernel", True)]
