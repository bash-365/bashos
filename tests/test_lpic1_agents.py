"""The harness for agents on the LPIC-1 course (lpic-1/agents/), without a model or a machine.

Git is real: a small repository with a bare one as its remote. The agent and `gh` are scripts, and
the practice machines are a class that says what a check would.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lpic-1" / "agents"))

import agent  # noqa: E402
import bench  # noqa: E402
import server  # noqa: E402

LAB = "104.6-links"

# Takes its next step from a file: {"write": {path: text}, "remove": [path], "answer": {...}}.
FAKE_AGENT = """
import json, pathlib, sys
steps = pathlib.Path(sys.argv[1])
prompt = sys.stdin.read()
todo = json.loads(steps.read_text())
step = todo.pop(0)
steps.write_text(json.dumps(todo))
for name, text in step.get("write", {}).items():
    path = pathlib.Path(name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
for name in step.get("remove", []):
    pathlib.Path(name).unlink()
print(json.dumps({"result": "Done.\\n```json\\n" + json.dumps(step["answer"]) + "\\n```", "total_cost_usd": 0.5}))
"""


def git(where, *arguments):
    done = subprocess.run(["git", "-C", str(where), *arguments], capture_output=True, text=True, check=True)
    return done.stdout.strip()


@pytest.fixture
def world(tmp_path, monkeypatch):
    """A repository with the course in it, its remote, an agent to script, and machines that obey."""
    repo, remote, steps = tmp_path / "repo", tmp_path / "remote.git", tmp_path / "steps.json"
    repo.mkdir()
    shutil.copytree(ROOT / "lpic-1", repo / "lpic-1", ignore=shutil.ignore_patterns(".lab", "__pycache__"))
    linked = ("LICENSE", "AGENTS.md", "docs/adr/0007-lpic-1-course.md", "docs/adr/0009-agents-on-the-course.md",
              "docs/adr/0010-a-local-model-takes-the-course.md", "docs/adr/0011-the-course-on-a-shared-platform.md",
              "site/README.md", "chui/README.md")
    for name in ("README.md", "features/features.yml", "tools/unwrap-prose.py", *linked):
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / name, repo / name)
    for key, value in {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
                       "GIT_COMMITTER_EMAIL": "t@example.com", "GIT_CONFIG_GLOBAL": "/dev/null"}.items():
        monkeypatch.setenv(key, value)
    git(tmp_path, "init", "-q", "--bare", "-b", "main", str(remote))
    git(repo, "init", "-q", "-b", "main")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "start")
    git(repo, "remote", "add", "origin", str(remote))
    git(repo, "push", "-q", "origin", "main")

    (tmp_path / "fake.py").write_text(FAKE_AGENT)
    config = tmp_path / "agents.toml"
    config.write_text(
        f'default = "fake"\n[fake]\nprogram = [{json.dumps(sys.executable)}, {json.dumps(str(tmp_path / "fake.py"))},'
        f' {json.dumps(str(steps))}]\nmodel = "none"\nanswer = "result"\nread = []\nedit = []\n'
    )
    tools = tmp_path / "bin"
    tools.mkdir()
    (tools / "gh").write_text(f'#!/bin/sh\nprintf "%s\\n" "$@" >{tmp_path}/gh.txt\necho https://example.com/pull/1\n')
    (tools / "podman").write_text("#!/bin/sh\nexit 1\n")
    for tool in tools.iterdir():
        tool.chmod(0o755)
    monkeypatch.setenv("PATH", str(tools), prepend=":")
    monkeypatch.setenv("LPIC1_AGENTS", str(tmp_path / "jobs"))
    monkeypatch.setenv("LPIC1_AGENTS_CONFIG", str(config))
    monkeypatch.setenv("LPIC1_STATE", str(tmp_path / "state"))
    monkeypatch.setattr(bench, "REPO", repo)
    monkeypatch.setattr(bench.Bench, "close", lambda self: None)
    # A script does the work when it says so, and the check notices exactly that.
    monkeypatch.setattr(bench.Bench, "replay", lambda self, finding: (True, "right" in finding["script"], "replayed"))
    monkeypatch.setattr(bench.Bench, "lab", lambda self, *arguments, stdin="": (0, f"ok      {arguments[-1]}"))
    monkeypatch.setattr(bench, "GATES", tuple(
        (name, coverage if name == "static checks" else gate) for name, gate in bench.GATES))

    class World:
        def __init__(self):
            self.tmp, self.repo, self.remote = tmp_path, repo, remote

        def run(self, *arguments, steps_=()):
            steps.write_text(json.dumps(list(steps_)))
            return agent.main([str(argument) for argument in arguments])

        def job(self):
            return agent.every_job()[-1]

    return World()


def coverage(job, machines):
    """tools/check without ShellCheck, which not every computer has."""
    status, output = bench.execute([sys.executable, Path(job.course, "tools", "check.py")], env=machines.env)
    return status == 0, output


def finding(kind="too-lax", script="echo right", **more):
    return {"severity": "must", "kind": kind, "lab": LAB, "where": "check.sh:1", "what": "A problem.",
            "why": "", "fix": "", "script": script} | more


def claims(*findings, **more):
    return {"answer": {"summary": "", "solved": True, "findings": list(findings)} | more}


def edit(text="# changed\nfinish\n", **answer):
    return {"write": {f"labs/{LAB}/check.sh": text},
            "answer": {"title": "fix(lpic-1): notice a copied link", "summary": "Better.", "not_fixed": []} | answer}


def test_a_claim_about_a_check_has_to_survive_its_replay(world):
    assert world.run("review", "104.6", steps_=[claims(
        finding(what="true"), finding(what="false", script="nothing"), finding("too-strict", what="also false"),
        finding(what="no script", script=""), finding("wrong", what="a fact", script=""),
    )]) == 0
    found = {one["what"]: one["severity"] for one in world.job().findings}
    assert found == {"true": "must", "false": "dropped", "also false": "dropped", "a fact": "must"}


def test_a_student_sees_the_task_and_not_the_solution(world):
    assert world.run("test", LAB, steps_=[claims()]) == 0
    folder = Path(world.job().folder)
    prompt = (folder / "1-test.prompt.md").read_text()
    assert "Useful:" in prompt and "finish" not in prompt and "solution.sh" not in prompt
    assert [file.name for file in (folder / "1-test.home").iterdir()] == ["task.md"]
    assert world.job().solved == {LAB: True}


def test_improve_ends_in_a_commit_and_pr_in_a_draft(world):
    # The review and the student come first, then the change, then a student and a reader for it.
    assert world.run("improve", "104.6", steps_=[
        claims(finding()), claims(), edit(not_fixed=[{"id": 1, "why": "It is right."}]), claims(), claims(finding("wrong", severity="could")),
    ]) == 0
    job = world.job()
    assert (job.status, job.rounds, job.cost) == ("ready", 1, 2.5)
    assert git(world.repo, "status", "--porcelain") == "" and git(world.repo, "branch", "--show-current") == "main"
    assert git(world.remote, "branch", "--list") == "* main", "nothing is published before pr"

    assert world.run("pr", job.id) == 0
    assert git(world.remote, "rev-parse", job.branch) == job.commit
    assert git(world.remote, "rev-parse", "main") == job.base
    asked = (world.tmp / "gh.txt").read_text()
    assert "--draft" in asked and "fix(lpic-1): notice a copied link" in asked
    body = (Path(job.folder) / "pull-request.md").read_text()
    assert "Not fixed, and why" in body and "It is right." in body and "Still open" in body and "solved 104.6" in body


def test_a_reproduced_finding_has_to_be_gone(world):
    # The machines go on saying that the check passes, so the finding is not fixed.
    assert world.run("improve", "104.6", "--quick", "--rounds", "2", steps_=[claims(finding()), claims(), edit(), edit("# again\nfinish\n")]) == 1
    job = world.job()
    assert (job.status, job.rounds, job.gates[-1]["name"], job.gates[-1]["ok"]) == ("failed", 2, "findings", False)
    assert "FAILED  finding 1" in (Path(job.folder) / "4-improve.prompt.md").read_text(), "the agent hears about it"
    assert world.run("pr", job.id) == 1
    assert git(world.remote, "branch", "--list") == "* main"


def test_what_the_other_agents_prove_is_replayed_too(world, monkeypatch):
    # The first change gets a remark. The second one satisfies it: from then on the check fails.
    monkeypatch.setattr(bench.Bench, "replay", lambda self, finding: (
        True, "second" not in Path(self.job.course, "labs", LAB, "check.sh").read_text(), "replayed"))
    assert world.run("improve", "104.6", "--note", "x", steps_=[
        edit(), claims(finding(what="The new hole.")), claims(), edit("# second\nfinish\n"), claims(), claims(),
    ]) == 0
    job = world.job()
    assert (job.status, job.rounds, job.findings[0]["id"]) == ("ready", 2, 1)
    assert "ok  finding 1 (too-lax)" in job.gates[-1]["detail"]
    body = agent.pull_request(job)
    assert "Found on the way, and fixed too" in body and "The new hole." in body and "Still open" not in body


def test_without_a_name_for_git_no_agent_is_started(world, monkeypatch):
    for key in ("GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL"):
        monkeypatch.delenv(key)
    git(world.repo, "config", "user.useConfigOnly", "true")
    assert world.run("improve", "104.6") == 1
    assert (world.job().status, world.job().calls) == ("failed", 0)


@pytest.mark.parametrize("path", ["lab", "tools/check", "labs/lib.sh", "labs/103.8-vi/check.sh", "../README.md", "quiz/quiz.py", ".lab/x"])
def test_an_agent_cannot_change_what_judges_it(world, monkeypatch, path):
    monkeypatch.setattr(bench.Bench, "lab", lambda *_: pytest.fail("ran a program after the scope was broken"))
    step = edit()
    step["write"][path] = "#!/bin/sh\nexit 0\n"
    assert world.run("improve", "104.6", "--note", "x", "--quick", "--rounds", "1", steps_=[step]) == 1
    assert [gate["name"] for gate in world.job().gates] == ["scope"]


def test_expand_adds_one_lab_and_counts_it(world):
    files = {f"labs/106.3-keys/{file.name}": file.read_text().replace("104.6", "106.3") for file in (ROOT / "lpic-1" / "labs" / LAB).iterdir()}
    answer = {"title": "feat(lpic-1): add a lab about keys", "summary": "New.", "not_fixed": []}
    before = len(bench.all_labs(world.repo / "lpic-1"))
    assert world.run("expand", "106.3", "--quick", steps_=[{"write": files, "answer": answer}]) == 0
    job = world.job()
    assert job.branch.startswith("feature/lpic-1-expand-106.3")
    for name in agent.COUNTED:
        assert f"{before + 1} labs" in (job.tree / name).read_text(), name
    # A new lab, but also a change to one that was there.
    files["labs/106.1-x11/check.sh"] = "finish\n"
    assert world.run("expand", "106.3", "--quick", "--rounds", "1", steps_=[{"write": files, "answer": answer}]) == 1


def test_again_goes_on_with_the_same_branch_and_drop_removes_it(world):
    assert world.run("improve", "104.6", "--note", "x", "--quick", steps_=[edit()]) == 0
    first = world.job()
    assert world.run("again", first.id, "say it better", "--quick", steps_=[edit("# better\nfinish\n", title="nonsense")]) == 0
    second = world.job()
    assert second.id == first.id and second.commit != first.commit
    assert git(second.tree, "rev-parse", "HEAD~1") == first.commit
    assert git(second.tree, "log", "-1", "--format=%s") == "fix(lpic-1): improve 104.6", "a bad title is replaced"
    assert world.run("again", first.id, "look once more", "--quick", steps_=[{"answer": {"title": "docs(lpic-1): same"}}]) == 0
    assert (world.job().status, world.job().commit) == ("ready", second.commit), "nothing to change is fine"
    (second.tree / "lpic-1" / "lab").write_text("changed by hand\n")
    assert world.run("pr", second.id) == 1, "only what passed the gates is published"
    assert world.run("drop", second.id) == 0
    assert agent.every_job() == [] and git(world.repo, "branch", "--list", "fix/*") == ""


def test_the_tools_of_each_kind_of_agent(world):
    assert world.run("review", "104.6", steps_=[claims()]) == 0
    folder = world.job().folder

    def names(mode):
        reply = server.Hands(folder, mode, LAB if mode == "student" else "").reply({"id": 1, "method": "tools/list"})
        return [tool["name"] for tool in reply["result"]["tools"]]

    assert names("student") == names("reader") == ["start", "run", "check"]
    assert names("author") == ["start", "run", "check", "test"]
    hands = server.Hands(folder, "reader")
    assert hands.reply({"method": "notifications/initialized"}) is None
    assert hands.reply({"id": 2, "method": "nope"})["error"]["code"] == -32601
    refused = hands.reply({"id": 3, "method": "tools/call", "params": {"name": "close", "arguments": {}}})
    assert refused["result"]["isError"], "only the listed tools can be called"


def test_claude_gets_no_shell_and_an_allowed_model(monkeypatch):
    monkeypatch.setenv("LPIC1_AGENTS_CONFIG", "/nonexistent")
    claude = agent.find_agent("claude")
    assert claude["model"] in ("claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5")
    assert "--restricted" in claude["options"] and "--strict-mcp-config" in claude["options"]
    for mode in ("read", "edit"):
        assert not {"Bash", "WebFetch", "default"} & set(claude[mode][claude[mode].index("--tools") + 1].split(","))
        assert "bypassPermissions" not in claude[mode]
