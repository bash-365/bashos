"""The LPIC-1 course (lpic-1/): the parts that need no practice machine.

`lpic-1/lab selftest` proves the labs themselves; the `lpic-1` workflow runs it.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _run(*command: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, capture_output=True, text=True, check=False)


def test_course_covers_the_objectives():
    result = _run(sys.executable, str(ROOT / "lpic-1" / "tools" / "check.py"))
    assert result.returncode == 0, result.stdout + result.stderr


def test_launcher_forwards_to_the_course_without_a_virtualenv():
    result = _run(str(ROOT / "bin" / "bashos"), "lpic-1", "list")
    assert result.returncode == 0, result.stderr
    assert len(result.stdout.splitlines()) == len(list((ROOT / "lpic-1" / "labs").glob("*/task.md")))


def test_course_names_the_command_the_person_typed():
    result = _run(str(ROOT / "bin" / "bashos"), "lpic-1", "nope")
    assert result.returncode == 1
    assert "see bashos lpic-1 help" in result.stderr
