# SPDX-License-Identifier: MIT
"""Reaching endTime is not convergence."""

import subprocess

import pytest

import eosim.integrations.openfoam as of

STEP = (
    "Time = 500\n\nsmoothSolver:  Solving for Ux, Initial residual = 0.42, Final residual = 0.03\n"
)


@pytest.fixture
def run(tmp_path, monkeypatch):
    (tmp_path / "system").mkdir()
    (tmp_path / "constant").mkdir()
    for name in ("controlDict", "fvSchemes", "fvSolution"):
        (tmp_path / "system" / name).touch()
    monkeypatch.setattr(of.shutil, "which", lambda name: name)
    runner = of.OpenFOAMRunner(case_dir=str(tmp_path))

    def run_with(log):
        def solver(cmd, **kw):
            if log is None:
                raise subprocess.TimeoutExpired(cmd, kw["timeout"])
            return subprocess.CompletedProcess(cmd, 0, log, "")

        monkeypatch.setattr(of.subprocess, "run", solver)
        return runner.run(), runner.get_status()

    return run_with


def test_running_out_of_iterations_is_not_convergence(run):
    result, status = run(STEP + "End\n\n")
    assert result["success"] is True
    assert (result["converged"], status["converged"]) == (False, False)


def test_the_solvers_own_message_is_convergence(run):
    result, status = run(STEP + "\nSIMPLE solution converged in 287 iterations\n\nEnd\n\n")
    assert (result["converged"], status["converged"]) == (True, True)


@pytest.mark.parametrize("later", [STEP + "End\n", None], ids=["not-converged", "timeout"])
def test_status_describes_the_latest_run(run, later):
    run("SIMPLE solution converged in 287 iterations\nEnd\n")
    result, status = run(later)
    assert (result["converged"], status["converged"]) == (False, False)
