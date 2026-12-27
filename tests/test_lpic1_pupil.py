"""The harness for a local model on the LPIC-1 course (lpic-1/agents/pupil.py), without a model or a machine.

A small HTTP server answers in the place of Ollama and llama.cpp, and the practice machines are a class
that says what a check would.
"""

from __future__ import annotations

import http.server
import json
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lpic-1" / "agents"))

import bench  # noqa: E402
import pupil  # noqa: E402
import shelf  # noqa: E402
import workbook  # noqa: E402

COURSE = ROOT / "lpic-1"
LAB = "103.7-regular-expressions"


@pytest.fixture
def world(tmp_path, monkeypatch):
    """A model that says `replies` in turn (the last one for ever), and machines whose check wants the word `right`."""
    asked, replies = [], ["```bash\necho right\n```"]

    class Server(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send({"models": [{"name": "small:latest", "digest": "abc"}]} if self.path == "/api/tags" else {"data": [{"id": "small"}]})

        def do_POST(self):
            asked.append(json.loads(self.rfile.read(int(self.headers["content-length"]))))
            text = replies.pop(0) if len(replies) > 1 else replies[0]
            self.send({"message": {"content": text}, "done_reason": "stop", "prompt_eval_count": 7, "eval_count": 3} if self.path == "/api/chat"
                      else {"choices": [{"message": {"content": text}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 7, "completion_tokens": 3}})

        def send(self, body):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

        def log_message(self, *_):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Server)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("LPIC1_AGENTS", str(tmp_path / "jobs"))
    monkeypatch.setenv("LPIC1_MODEL_URL", f"http://127.0.0.1:{server.server_port}")
    monkeypatch.setenv("LPIC1_MODEL", "small")
    monkeypatch.setattr(pupil, "end_with", lambda folder: None)

    class Machines:
        environments, scripts = [], []

        def __init__(self, job, internet=True, seconds=0):
            self.done = False
            self.environments.append(internet)

        def start(self, lab):
            return 0, ""

        def lab(self, *arguments, stdin=""):
            self.done = False
            return 0, ""

        def machine_of(self, lab):
            return "debian"

        def run(self, script, user="student", machine="debian"):
            self.scripts.append((user, script))
            if script.startswith("check"):
                return (0 if self.done or "always" in script else 1), ""
            self.done = self.done or "right" in script
            return (1 if "broken" in script else 0), "printed"

        def check(self, lab):
            return (0, "  ok       one\n  ok       two") if self.done else (1, "  ok       one\n  missing  two\n\nNot there yet. Read")

        def close(self):
            pass

    monkeypatch.setattr(pupil, "Bench", Machines)
    monkeypatch.setattr(workbook, "Bench", Machines)
    Machines.environments.clear()
    Machines.scripts.clear()
    yield type("World", (), {"asked": asked, "replies": replies, "machines": Machines, "jobs": tmp_path / "jobs"})
    server.shutdown()


def result(capsys, *arguments):
    assert pupil.main([*arguments, "--json"]) == 0
    return json.loads(capsys.readouterr().out)


@pytest.mark.parametrize("api", ["ollama", "openai"])
def test_a_lab_is_judged_by_its_check_and_a_failure_goes_back(world, capsys, api):
    world.replies[:] = ["```bash\necho wrong\n```", "I see.\n```bash\necho right\n```"]
    found = result(capsys, "labs", "103.7", "--api", api)
    (item,) = found["items"]
    assert (item["id"], item["passed"], item["tries"], item["done"], item["points"]) == (LAB, True, 2, 1, 1)
    second = world.asked[1]["messages"][-1]["content"]
    assert "missing  two" in second and "printed" in second and "Not there yet" not in second
    assert world.machines.environments == [False], "a script that nobody has read must not reach the internet"


def test_the_task_does_not_say_which_page_to_read(world, capsys):
    result(capsys, "labs", "103.7", "--tries", "1")
    said = json.dumps(world.asked[0])
    assert "Objective" not in said and "These pages" not in said
    result(capsys, "labs", "103.7", "--tries", "1", "--read")
    book = world.asked[1]["messages"][0]["content"]
    assert "## Working in a machine" in book and "## 103.7 " in book


def test_every_lab_finds_its_section_of_the_notes():
    pages = shelf.Shelf(COURSE)
    lost = [lab for lab in pupil.labs_for([], "all") if [name for name, _ in pages.find(pupil.task_of(lab))] != [lab.split("-")[0]]]
    assert not lost


def test_the_halves_are_apart_and_need_no_internet():
    dev, test = (set(pupil.labs_for([], part)) for part in ("dev", "test"))
    assert dev and test and not dev & test
    assert not [lab for lab in dev | test if "internet: yes" in pupil.head(lab)]
    assert {pupil.part_of(name.split("/")[0]) for name in pupil.questions_for("dev")} == {"dev"}


def test_two_runs_are_compared_item_by_item(world, capsys):
    before = result(capsys, "labs", "103.7", "--tries", "1", "--repeat", "2")["run"]
    world.replies[:] = ["```bash\necho wrong\n```"]
    after = result(capsys, "labs", "103.7", "--tries", "1", "--repeat", "2")["run"]
    assert pupil.main(["report", before, after]) == 0
    said = capsys.readouterr().out
    assert "work done: -100%" in said and f"100% ->   0%  {LAB}" in said
    assert pupil.main(["gaps", after]) == 0
    assert "missing 2 times  two" in capsys.readouterr().out


def test_a_question_is_marked(world, capsys):
    world.replies[:] = ['{"answer": ["A"]}']
    found = result(capsys, "quiz", "--part", "dev")
    assert len(found["items"]) == len(pupil.questions_for("dev"))
    assert 0 < sum(item["passed"] for item in found["items"]) < len(found["items"])


def test_another_version_of_the_model_is_refused(world, capsys):
    assert pupil.main(["quiz", "--digest", "sha256:other"]) == 2
    assert "sha256:abc" in capsys.readouterr().err
    assert pupil.main(["quiz", "--model", "large"]) == 2


def test_an_unknown_run_is_named(world, capsys):
    assert pupil.main(["report", "labs-1"]) == 2
    assert "no run 'labs-1'" in capsys.readouterr().err


def test_the_notes_become_skills(tmp_path):
    folders = shelf.write_skills(COURSE, tmp_path)
    assert len(folders) == 10 and len({folder.name for folder in folders}) == 10
    for folder in folders:
        text = (folder / "SKILL.md").read_text()
        assert text.startswith(f"---\nname: {folder.name}\ndescription: ")
        for page in (folder / "references").iterdir():
            assert f"(references/{page.name})" in text
            assert "../" not in page.read_text(), "a skill has no other file of the course"
    assert len(list(tmp_path.glob("*/references/*.md"))) == 42


EXERCISE = "TASK: Make {what}.\n\nSETUP:\n```bash\n{setup}\n```\n\nCHECK:\n```bash\ncheck {check} || exit 1\n```"


def test_an_exercise_counts_when_a_machine_agrees(world, capsys):
    good = EXERCISE.format(what="the file moon", setup="true", check="it")
    world.replies[:] = [EXERCISE.format(what="x", setup="broken", check="it"), EXERCISE.format(what="x", setup="true", check="always"), good,
                        "```bash\nright\n```", "```bash\nwrong\n```"]
    assert pupil.main(["exercises", "--count", "1", "--workers", "1"]) == 0
    assert "the setup fails" in world.asked[1]["messages"][-1]["content"]
    assert "the check passes before the work" in world.asked[2]["messages"][-1]["content"]
    assert pupil.main(["dataset", "first", "--author", "another=sha256:abc", "--licence", "x"]) == 2
    capsys.readouterr()
    assert pupil.main(["dataset", "first", "--author", "small=sha256:abc", "--licence", "Apache-2.0"]) == 0
    place = world.jobs / "datasets" / "first"
    (line,) = (place / "train.jsonl").read_text().splitlines()
    assert json.loads(line)["messages"] == [
        {"role": "user", "content": "Make the file moon."}, {"role": "assistant", "content": "```bash\nright\n```"}]
    assert json.loads((place / "manifest.json").read_text())["examples"] == 1


@pytest.mark.parametrize("task", [
    "In `~/shell` there is a file whose name is a single asterisk: `*`. Delete it, and nothing else.",
    "Write hf_abcdefghijklmnopqrstuvwxyz0123 into the file token.",
])
def test_a_copy_of_the_course_and_a_secret_stay_out(world, capsys, task):
    records = shelf.Records(bench.jobs_folder() / "pupil.db")
    records.begin("exercises-1", "exercises", type("Model", (), {"name": "small", "digest": ""}), {}, "")
    records.keep("exercises-1", 0, {"state": "solved", "task": task, "tries": [{"script": "right", "passed": True}]})
    records.end("exercises-1")
    records.close()
    assert pupil.main(["dataset", "bad", "--author", "small=x", "--licence", "x"]) == 2
    assert not (world.jobs / "datasets" / "bad").exists()


def test_exercises_come_from_the_half_for_tuning():
    seeds = workbook.seeds()
    assert ("103.7", "grep") in seeds and ("104.6", "ln") in seeds
    assert all(objective.count(".") == 1 for objective, _ in seeds)
