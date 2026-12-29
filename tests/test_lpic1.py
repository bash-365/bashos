"""The LPIC-1 course (lpic-1/): the parts that need no practice machine.

`lpic-1/lab selftest` proves the labs themselves; the `lpic-1` workflow runs it.
"""

from __future__ import annotations

import collections
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _run(*command: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, capture_output=True, text=True, check=False)


def test_course_covers_the_objectives():
    result = _run(sys.executable, str(ROOT / "lpic-1" / "tools" / "check.py"))
    assert result.returncode == 0, result.stdout + result.stderr


def test_a_mock_exam_draws_as_many_questions_as_the_weights(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "lpic-1" / "quiz"))
    import quiz

    weights = {number: objective["weight"] for number, objective in quiz.load_objectives().items()}
    for which in ("101", "102"):
        paper = quiz.paper(which)
        assert len(paper) == 60 == len({question["ask"] for question in paper})
        assert all(weights[number] == count for number, count in collections.Counter(q["objective"] for q in paper).items())


def test_the_course_file_has_everything():
    result = _run(sys.executable, str(ROOT / "lpic-1" / "tools" / "course.py"))
    assert result.returncode == 0, result.stderr
    course = json.loads(result.stdout)
    labs = {path.parent.name for path in (ROOT / "lpic-1").glob("labs/*/task.md")}
    objectives = {objective["id"] for objective in course["objectives"]}
    assert course["schema"] == "study/course/v1"
    assert {lab["id"] for lab in course["labs"]} == labs
    assert {lesson["id"] for lesson in course["lessons"]} == objectives and len(objectives) == 42
    assert len({question["id"] for question in course["questions"]}) == len(course["questions"]) >= 360


def test_launcher_forwards_to_the_course_without_a_virtualenv():
    result = _run(str(ROOT / "bin" / "bashos"), "lpic-1", "list")
    assert result.returncode == 0, result.stderr
    assert len(result.stdout.splitlines()) == len(list((ROOT / "lpic-1" / "labs").glob("*/task.md")))


def test_course_names_the_command_the_person_typed():
    result = _run(str(ROOT / "bin" / "bashos"), "lpic-1", "nope")
    assert result.returncode == 1
    assert "see bashos lpic-1 help" in result.stderr
