# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""sim_launch must not hand the MCP server's stdin, the client's requests, to the simulator."""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# Stands in for a simulator that reads its console, as qemu -nographic does.
FAKE_EOSIM = """
import sys
data = sys.stdin.read()
open("simulator-read.tmp", "w").write(data)
import os
os.replace("simulator-read.tmp", "simulator-read.txt")
"""

SERVER = """
import os, sys, time
from eosim.mcp.tools import call_tool

assert call_tool("sim_launch", {"platform": "arm-mcu", "dry_run": False})["ok"]
deadline = time.monotonic() + 30
while not os.path.exists("simulator-read.txt") and time.monotonic() < deadline:
    time.sleep(0.05)
sys.stdout.write(sys.stdin.read())
"""


def test_launched_simulator_does_not_consume_client_requests(tmp_path):
    # `python -m eosim` looks in the cwd first, so sim_launch starts this stand-in.
    (tmp_path / "eosim").mkdir()
    (tmp_path / "eosim" / "__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "eosim" / "__main__.py").write_text(FAKE_EOSIM, encoding="utf-8")
    driver = tmp_path / "driver"
    driver.mkdir()
    (driver / "server.py").write_text(SERVER, encoding="utf-8")

    res = subprocess.run(
        [sys.executable, str(driver / "server.py")],
        input="next request",
        capture_output=True,
        text=True,
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": str(ROOT)},
        timeout=60,
    )

    assert res.returncode == 0, res.stderr
    assert (tmp_path / "simulator-read.txt").read_text(encoding="utf-8") == ""
    assert res.stdout == "next request"
