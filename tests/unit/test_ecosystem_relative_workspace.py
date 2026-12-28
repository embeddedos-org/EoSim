# SPDX-License-Identifier: MIT
"""A repo's result must not depend on how the workspace path was written."""

import pytest

from eosim.integrations import ecosystem as eco


@pytest.mark.parametrize("relative", [True, False])
def test_src_layout_repo_passes(tmp_path, monkeypatch, relative):
    repo = tmp_path / "ws" / "ebuild"
    (repo / ".git").mkdir(parents=True)
    (repo / "pyproject.toml").touch()
    (repo / "src" / "ebuild_pkg").mkdir(parents=True)
    (repo / "src" / "ebuild_pkg" / "__init__.py").write_text("ANSWER = 42\n", encoding="utf-8")
    (repo / "tests").mkdir()
    (repo / "tests" / "test_answer.py").write_text(
        "import ebuild_pkg\n\ndef test_answer():\n    assert ebuild_pkg.ANSWER == 42\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)

    report = eco.run_ecosystem_tests("ws" if relative else str(tmp_path / "ws"), simulate=False)

    (r,) = report.results
    assert (r.status, r.tests_passed) == (eco.PASS, 1), r.output
