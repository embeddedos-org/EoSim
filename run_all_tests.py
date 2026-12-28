#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 EoS Project
"""Run every test under tests/ with pytest and exit with its status."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    cmd = [sys.executable, "-m", "pytest", "tests"]
    print("Executing:", " ".join(cmd), flush=True)
    # pytest also exits non-zero (5) when it collects no tests.
    returncode = subprocess.run(cmd, cwd=ROOT).returncode
    print("TESTS PASSED" if returncode == 0 else f"TESTS FAILED (pytest exit code {returncode})")
    return returncode


if __name__ == "__main__":
    sys.exit(main())
