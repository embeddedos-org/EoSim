# SPDX-License-Identifier: MIT
"""The image's HEALTHCHECK must be a command Docker can run.

Docker is not available in the unit test run, so this applies its parsing rule:
text after CMD is the exec form only when it is a JSON array, else it goes to a
shell, where a leading ``[`` is not a command.
"""

import json
import re
from pathlib import Path

from click.testing import CliRunner

from eosim.cli.main import cli

ROOT = Path(__file__).resolve().parents[2]


def _healthcheck():
    text = (ROOT / "Dockerfile").read_text(encoding="utf-8").replace("\\\n", " ")
    return re.search(r"^HEALTHCHECK .*?CMD (.+)$", text, re.M)[1].strip()


def test_healthcheck_is_exec_form_and_the_command_works():
    argv = json.loads(_healthcheck())
    assert argv[0] == "eosim"
    assert CliRunner().invoke(cli, argv[1:]).exit_code == 0
