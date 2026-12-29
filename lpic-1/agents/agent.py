"""Lets a local agent review, test, improve and expand the course. `./lab agent` runs it.

The agent's own program thinks, and this one does the rest: it prepares a copy to work on, tells the
agent what to do, replays what it claims, runs the gates, and opens a pull request when it is told to.
It needs Git, Podman and Python 3.11 or later, and `gh` for the pull requests.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import secrets
import shutil
import signal
import sys
import time
import tomllib
from pathlib import Path

import bench
from bench import COURSE, Bench, Job, Problem, execute, git, labs_of, run_gates

sys.path.insert(0, str(COURSE / "quiz"))
import quiz  # noqa: E402

HERE = Path(__file__).resolve().parent
COMMAND = f"{os.environ.get('LPIC1_COMMAND', './lab')} agent"
KINDS = ("too-strict", "too-lax", "unclear", "wrong", "broken")
COUNTED = ("README.md", "lpic-1/README.md", "features/features.yml")  # they say how many labs there are
TITLE = re.compile(r"(feat|fix|docs|refactor|test)\(lpic-1\): \S.{1,60}")

TOOLS = """## Your tools

`start` gives you fresh practice machines with a lab set up, `run` runs commands in them, and `check` checks the work done there. The machines are thrown away afterwards, so break what you like. You have no shell on this computer, and nobody can answer a question: decide yourself, and say what you decided.
"""

ANSWER = """## Your answer

End with one JSON object, and nothing after it:

```json
{
  "summary": "One or two sentences.",%s
  "findings": [
    {
      "severity": "must",
      "kind": "too-strict",
      "lab": "%s",
      "where": "labs/%s/check.sh:3",
      "what": "The check refuses a relative link.",
      "why": "The task asks for a link, and does not say which kind.",
      "fix": "Compare where the link leads, not its text.",
      "script": "ln -s ../data/today ~/links/today"
    }
  ]
}
```

- `severity`: `must` when it misleads a student or lets wrong work pass, otherwise `could`.
- `kind`: `too-strict`, `too-lax`, `unclear`, `wrong` (a fact), or `broken` (it does not run).
- `script`: needed for `too-strict` and `too-lax`. It holds everything the student types, from the first command to the last. It is run again as `student` with `bash -e` in a fresh machine with the lab set up, and then the lab is checked. If the check does not say what you claim, the finding is dropped. For other kinds, leave it empty.
"""


def say(text="") -> None:
    print(text, flush=True)


# --- agents -------------------------------------------------------------------------------------


def load_agents() -> dict:
    agents = tomllib.loads((HERE / "agents.toml").read_text())
    config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config", "bashos", "lpic-1-agents.toml")
    own = Path(os.environ.get("LPIC1_AGENTS_CONFIG") or config)
    if own.is_file():
        agents |= tomllib.loads(own.read_text())
    return agents


def find_agent(name) -> dict:
    agents = load_agents()
    entry = agents.get(name)
    if not isinstance(entry, dict):
        known = [name for name, entry in agents.items() if isinstance(entry, dict)]
        raise Problem(f"no agent '{name}'; there are: {', '.join(known)}")
    if "like" in entry:
        entry = find_agent(entry["like"]) | entry
    return entry


def ask(job, mode, brief, words, lab="") -> str:
    """Gives the agent a brief, and returns its last message. The mode is student, reader or author."""
    entry = find_agent(job.agent)
    job.save(calls=job.calls + 1)
    name = f"{job.calls}-{brief}"
    folder = Path(job.folder)
    prompt = fill((HERE / "briefs" / f"{brief}.md").read_text(), words)
    (folder / f"{name}.prompt.md").write_text(prompt)

    # A student starts in a directory of its own, so that the solution is not next to the task.
    where = Path(job.course)
    if mode == "student":
        where = folder / f"{name}.home"
        where.mkdir()
        (where / "task.md").write_text(words["task"])

    serve = [str(HERE / "agent.py"), "serve", job.folder, mode, *([lab] if lab else [])]
    (folder / "mcp.json").write_text(json.dumps({"mcpServers": {"lpic1": {"command": sys.executable, "args": serve}}}))
    answer = folder / f"{name}.answer"
    values = {"mcp": str(folder / "mcp.json"), "serve": json.dumps(serve), "answer": str(answer), "model": job.model}
    options = entry.get("options", []) + (entry.get("choose", []) if job.model else []) + entry["edit" if mode == "author" else "read"]
    command = entry["program"] + [re.sub(r"\{(\w+)\}", lambda found: values.get(found[1], found[0]), part) for part in options]

    # The agent never needs the keys to GitHub. CLAUDECODE would tell it that it runs inside another.
    env = {key: value for key, value in os.environ.items() if key not in ("GH_TOKEN", "GITHUB_TOKEN", "CLAUDECODE")}
    log = folder / f"{name}.log"
    say(f"  {job.agent} works as {mode} ({brief}) ... follow it with: tail -f {folder / 'tools.log'}")
    begin = time.monotonic()
    try:
        status, output = execute(command, stdin=prompt, cwd=where, env=env, timeout=60 * entry.get("minutes", 60))
    finally:
        Bench(job).close()
    log.write_text(output)
    text, cost = output, 0
    if "answer" in entry:
        report = read_json(output, entry["answer"])
        text, cost = str(report[entry["answer"]]), report.get("total_cost_usd") or 0
        if report.get("is_error"):
            status = status or 1
    elif answer.is_file():
        text = answer.read_text()
    job.save(cost=job.cost + cost)
    say(f"  done after {(time.monotonic() - begin) / 60:.1f} minutes" + (f", ${cost:.2f}" if cost else ""))
    if status:
        raise Problem(f"{job.agent} ended with status {status}; see {log}\n{text[-600:].strip()}")
    answer.write_text(text)
    return text


def fill(text, words) -> str:
    return re.sub(r"\{\{(\w+)\}\}", lambda found: str(words[found[1]]), text)


def read_json(text, key) -> dict:
    """The last JSON object in the text that has the key."""
    decoder, found, place = json.JSONDecoder(strict=False), None, 0
    while (place := text.find("{", place)) >= 0:
        try:
            value, place = decoder.raw_decode(text, place)
        except ValueError:
            place += 1
            continue
        if key in value:
            found = value
    if found is None:
        raise Problem(f"the agent's answer has no JSON object with '{key}':\n{text[-600:].strip()}")
    return found


# --- findings -----------------------------------------------------------------------------------


def about(job) -> dict:
    """What every brief says about the objective."""
    objective = quiz.load_objectives()[job.objective]
    topic = job.objective.split(".")[0]
    notes = next(Path(job.course, "notes").glob(f"{topic}-*.md"))
    labs = labs_of(job.course, job.objective)
    return {
        "objective": job.objective,
        "title": objective["title"],
        "weight": objective["weight"],
        "questions": 3 * objective["weight"],
        "notes": f"notes/{notes.name}",
        "quiz": f"quiz/exam-{'101' if int(topic) <= 104 else '102'}.toml",
        "labs": ", ".join(f"`labs/{lab}/`" for lab in labs) or "none",
        "note": f"The person who started you adds: {job.note}\n" if job.note else "",
        "tools": TOOLS,
        "answer": ANSWER % ("", *[labs[0] if labs else "104.6-links"] * 2),
    }


def investigate(job, brief, lab="", **words) -> list[dict]:
    """Has an agent look for problems, and replays what it says about a check."""
    mode = "student" if brief == "test" else "reader"
    words = about(job) | words
    if lab:
        words |= {"lab": lab, "task": Path(job.course, "labs", lab, "task.md").read_text().split("---\n", 2)[2].strip()}
        words["answer"] = ANSWER % ('\n  "solved": true,', lab, lab)
    report = read_json(ask(job, mode, brief, words, lab), "findings")
    if lab:
        job.save(solved=job.solved | {lab: bool(report.get("solved"))})
    known, machines, findings = labs_of(job.course, job.objective), Bench(job), []
    for raw in report["findings"]:
        finding = {key: str(raw.get(key) or "").strip() for key in ("severity", "kind", "lab", "where", "what", "why", "fix", "script")}
        if finding["severity"] != "must":
            finding["severity"] = "could"
        if finding["kind"] not in KINDS:
            finding["kind"] = "wrong"
        if finding["lab"] not in known:
            finding["lab"] = lab or (known[0] if len(known) == 1 else "")
        finding["by"] = brief
        if finding["kind"] in ("too-strict", "too-lax"):
            if not finding["script"] or not finding["lab"]:
                continue
            ended, passed, said = machines.replay(finding)
            finding["replay"] = said
            finding["reproduced"] = passed if finding["kind"] == "too-lax" else ended and not passed
            if not finding["reproduced"]:
                finding["severity"] = "dropped"
        findings.append(finding)
    return findings


def number(findings) -> list[dict]:
    order = {"must": 0, "could": 1, "dropped": 2}
    return [finding | {"id": place} for place, finding in enumerate(sorted(findings, key=lambda one: order[one["severity"]]), 1)]


def valid(findings) -> list[dict]:
    return [finding for finding in findings if finding["severity"] != "dropped"]


def describe(finding, script=False) -> str:
    proof = " (reproduced)" if finding.get("reproduced") else ""
    text = f"{finding.get('id', '-')}. **{finding['severity']}, {finding['kind']}**{proof}, {finding['where'] or finding['lab']}: {finding['what']}"
    text += "".join(f" {part}" for part in (finding["why"], finding["fix"] and f"Proposed: {finding['fix']}") if part)
    if script and finding["script"]:
        text += f"\n\n```bash\n{finding['script']}\n```\n"
    return text


def show_findings(findings) -> None:
    for finding in findings:
        proof = "  reproduced" if finding.get("reproduced") else "  the replay did not confirm it" if finding["severity"] == "dropped" else ""
        say(f"\n{finding.get('id', '-')}. {finding['severity']:8} {finding['kind']:11} {finding['where'] or finding['lab']}{proof}")
        for part in ("what", "why", "fix"):
            if finding[part]:
                quiz.show(finding[part], "     ")
    if not findings:
        say("\nNo findings.")


# --- commands -----------------------------------------------------------------------------------


def objectives_of(target) -> list[str]:
    """An objective (103.7), a lab (103.7-regular-expressions), or a topic (103) with all its objectives."""
    known = quiz.load_objectives()
    name = target.split("-")[0]
    found = [objective for objective in known if name in (objective, objective.split(".")[0])]
    if not found or ("-" in target and target not in labs_of(COURSE, name)):
        raise Problem(f"'{target}' is not an objective (103.7), a topic (103) or a lab")
    return found


def new_job(kind, objective, options) -> Job:
    if not shutil.which("podman"):
        raise Problem("Podman is not here. Run this where ./lab works, and not inside a Flatpak or another sandbox")
    now = datetime.datetime.now()
    folder = bench.jobs_folder() / f"{kind}-{objective}-{now:%m%d-%H%M}-{secrets.token_hex(2)}"
    folder.mkdir(parents=True)
    agent = options.agent or load_agents()["default"]
    job = Job(str(folder), kind, objective, agent, options.model or find_agent(agent).get("model", ""), note=options.note)
    job.save()
    say(f"\n{job.id}: {quiz.load_objectives()[objective]['title']}")
    return job


def cmd_review(options, objective) -> None:
    job = new_job("review", objective, options)
    with working(job):
        job.save(findings=number(investigate(job, "review")), status="done")
    show_findings(job.findings)
    next_step(job)


def cmd_test(options, objective) -> None:
    labs = [options.target] if "-" in options.target else labs_of(COURSE, objective)
    if not labs:
        say(f"{objective} has no lab.")
        return
    job = new_job("test", objective, options)
    with working(job):
        findings = [finding for lab in labs for finding in investigate(job, "test", lab)]
        job.save(findings=number(findings), status="done")
    for lab, solved in job.solved.items():
        say(f"\n{lab}: the agent {'solved' if solved else 'could NOT solve'} it from the task alone")
    show_findings(job.findings)
    next_step(job)


def next_step(job) -> None:
    if valid(job.findings):
        say(f"\nTo have these fixed: {COMMAND} improve {job.objective} --from {job.id}")


def cmd_improve(options, objective) -> None:
    job = new_job("improve", objective, options)
    with working(job):
        findings = []
        for source in options.source or []:
            other = Job.load(bench.jobs_folder() / source)
            if other.objective != objective:
                raise Problem(f"{source} is about {other.objective}, not {objective}")
            findings += valid(other.findings)
        copy(job, options.base)
        if not options.source and not options.note:
            findings = investigate(job, "review")
            for lab in labs_of(job.course, objective):
                findings += investigate(job, "test", lab)
        job.save(findings=number(valid(findings)))
        show_findings(job.findings)
        if not job.findings and not job.note:
            job.save(status="nothing to do")
            return
        change(job, options)
    finish(job, options)


def cmd_expand(options, objective) -> None:
    job = new_job("expand", objective, options)
    with working(job):
        copy(job, options.base)
        change(job, options)
    finish(job, options)


def cmd_again(options) -> None:
    """One more round on a change, for what a person or a check on GitHub said about it."""
    job = Job.load(bench.jobs_folder() / options.job)
    if job.kind not in bench.ALLOWED or not job.branch:
        raise Problem(f"{job.id} is not a change")
    job.save(note=options.note, status="running", rounds=0)
    with working(job):
        change(job, options)
    finish(job, options)


class working:
    """A job that ends in any way but the right one is marked as failed, and leaves no machine behind."""

    def __init__(self, job):
        self.job = job

    def __enter__(self):
        return self.job

    def __exit__(self, kind, error, trace):
        Bench(self.job).close()
        if kind:
            self.job.save(status="failed")


def copy(job, base) -> None:
    """A Git worktree on a branch of its own, so that your files stay as they are."""
    git(bench.REPO, "var", "GIT_AUTHOR_IDENT")  # fails now, not after an hour of work, if Git has no name for you
    remote, _, onto = base.rpartition("/")
    if remote:
        status, output = execute(["git", "-C", bench.REPO, "fetch", "-q", remote, onto], timeout=120)
        if status:
            say(f"  could not fetch {base}, so this starts from the last known one: {output.strip()}")
    tree = Path(job.folder, "tree")
    branch = f"{'feature' if job.kind == 'expand' else 'fix'}/lpic-1-{job.id}"
    commit = git(bench.REPO, "rev-parse", "--verify", f"{base}^{{commit}}").strip()
    git(bench.REPO, "worktree", "add", "-q", "-b", branch, tree, commit)
    job.save(course=str(tree / "lpic-1"), base=commit, onto=onto or base, branch=branch)


def change(job, options) -> None:
    """The author works, the gates and two other agents look at it, and what they say goes back."""
    machines, trouble = Bench(job), ""
    while job.rounds < options.rounds:
        job.save(rounds=job.rounds + 1)
        say(f"\nRound {job.rounds} of at most {options.rounds}")
        text = ask(job, "author", job.kind, about(job) | expansion(job) | {
            "findings": "\n".join(describe(finding, script=True) for finding in job.findings),
            "round": again(job, trouble),
        })
        job.save(answer=read_change(job, text))
        prose = [job.tree / name for name in bench.changes(job, job.base) if name.endswith(".md") and (job.tree / name).is_file()]
        if prose:
            execute([sys.executable, bench.REPO / "tools" / "unwrap-prose.py", "--write", *prose])
        if not bench.changes(job, job.base):
            job.save(status="nothing to do", gates=[])
            return
        job.save(gates=run_gates(job, machines), remarks=[])
        for gate in job.gates:
            say(f"  {'ok' if gate['ok'] else 'FAILED':7} {gate['name']}")
        failed = [gate for gate in job.gates if not gate["ok"]]
        if failed:
            trouble = f"The gate \"{failed[0]['name']}\" failed:\n\n```\n{failed[0]['detail'][-8000:]}\n```"
            say(indent(failed[0]["detail"][-1500:]))
            continue
        if not options.quick:
            job.save(remarks=number(valid(opinions(job))))
            show_findings(job.remarks)
        must = [remark for remark in job.remarks if remark["severity"] == "must"]
        if not must or job.rounds == options.rounds:
            break
        # From now on these are findings like the others: what proved them has to end differently.
        must = [remark | {"id": len(job.findings) + place, "round": job.rounds} for place, remark in enumerate(must, 1)]
        job.save(findings=job.findings + must)
        trouble = "The gates passed. Two other agents looked at the change, and said:\n\n" + "\n".join(map(describe, must))
    if not job.gates or not all(gate["ok"] for gate in job.gates):
        raise Problem(f"the gates still fail after {job.rounds} rounds; the work is in {job.course}\n"
                      f"Go on with: {COMMAND} again {job.id} \"what to do\"")
    commit(job)


def opinions(job) -> list[dict]:
    """What the gates cannot decide: a student does each changed lab, and a reader reads the change."""
    findings = []
    for lab in bench.changed_labs(job):
        findings += investigate(job, "test", lab)
        if not job.solved[lab]:
            findings.append({
                "severity": "must", "kind": "unclear", "lab": lab, "where": f"labs/{lab}/task.md", "by": "test", "script": "", "fix": "",
                "what": "An agent who saw only the task could not solve this lab.", "why": "",
            })
    selftest = next(gate["detail"] for gate in job.gates if gate["name"] == "self-test")
    refused = [f"Not fixed: finding {entry.get('id')}, because {entry.get('why')}" for entry in job.answer["not_fixed"]]
    return findings + investigate(
        job, "read", diff=difference(job), selftest=selftest,
        author="\n".join([job.answer["title"], job.answer["summary"], *map(describe, job.findings), *refused]),
    )


def difference(job) -> str:
    git(job.tree, "add", "--intent-to-add", "--", "lpic-1")
    text = git(job.tree, "diff", job.base, "--", "lpic-1")
    return text if len(text) < 60_000 else text[:60_000] + "\n[... the rest is in the files ...]"


def again(job, trouble) -> str:
    if not bench.changes(job, job.base):
        return ""
    refused = "\n".join(f"- finding {entry.get('id')}: {entry.get('why')}" for entry in job.answer.get("not_fixed", []))
    return (
        f"## You are not the first\n\nThis was done before you, and is in the files:\n\n```diff\n{difference(job)}\n```\n\n"
        "Your answer is about the whole change, and replaces the one before: "
        f"{job.answer.get('title', '')}. {job.answer.get('summary', '')}\n\n"
        + (f"These were not fixed. Name them again if that still holds:\n\n{refused}\n\n" if refused else "")
        + trouble
    )


def expansion(job) -> dict:
    """What a new lab could be about: the terms of the objective that none of its labs mentions."""
    terms = quiz.load_objectives()[job.objective]["terms"]
    text = "".join(file.read_text() for lab in labs_of(job.course, job.objective) for file in Path(job.course, "labs", lab).iterdir())
    untouched = [term for term in terms if term.lower() not in text.lower()]
    return {"terms": ", ".join(terms), "untouched": ", ".join(untouched) or "nothing: find a new angle"}


def read_change(job, text) -> dict:
    """The work is in the files. An answer that cannot be read costs the title, not the work."""
    try:
        answer = read_json(text, "title")
    except Problem:
        answer = {}
    title = " ".join(str(answer.get("title", "")).split())
    if not TITLE.fullmatch(title):
        verb = "feat(lpic-1): add a lab for" if job.kind == "expand" else "fix(lpic-1): improve"
        title = f"{verb} {job.objective}"
    refused = [entry for entry in answer.get("not_fixed") or [] if isinstance(entry, dict)]
    return {"title": title, "summary": str(answer.get("summary") or "").strip(), "not_fixed": refused}


def commit(job) -> None:
    count = len(bench.all_labs(job.course))
    if job.kind == "expand":
        for name in COUNTED:
            file = job.tree / name
            file.write_text(re.sub(r"\b\d+ labs\b", f"{count} labs", file.read_text()))
    git(job.tree, "add", "-A", "--", "lpic-1", *COUNTED)
    by = f"{job.agent}, {job.model}" if job.model else job.agent
    if git(job.tree, "status", "--porcelain"):  # another round may find that all is well
        git(job.tree, "commit", "-q", "-F", "-", stdin=f"{job.answer['title']}\n\n{job.answer['summary']}\n\nMade-by: ./lab agent {job.kind} ({by})\n")
    job.save(commit=git(job.tree, "rev-parse", "HEAD").strip(), status="ready")


def finish(job, options) -> None:
    if job.status != "ready":
        say(f"\n{job.id}: {job.status}")
        return
    say(f"\nReady: {job.answer['title']}\n  read it   git -C {job.tree} show\n  publish   {COMMAND} pr {job.id}\n  discard   {COMMAND} drop {job.id}")
    if options.pr:
        publish(job)


def cmd_pr(options) -> None:
    publish(Job.load(bench.jobs_folder() / options.job))


def publish(job) -> None:
    """Pushes the branch and opens a draft. It never merges, and never pushes to another branch."""
    if job.status not in ("ready", "published"):
        raise Problem(f"{job.id} is not ready ({job.status})")
    if git(job.tree, "rev-parse", "HEAD").strip() != job.commit or bench.changes(job):
        raise Problem(f"{job.tree} is not what passed the gates. Run {COMMAND} again {job.id} \"check it\"")
    remote = git(bench.REPO, "remote").split()[0]
    git(job.tree, "push", "-q", "-u", remote, f"HEAD:refs/heads/{job.branch}")
    if not job.pr:
        body = Path(job.folder, "pull-request.md")
        body.write_text(pull_request(job))
        command = ["gh", "pr", "create", "--draft", "--base", job.onto, "--head", job.branch, "--title", job.answer["title"], "--body-file", body]
        status, output = execute(command, cwd=job.tree, timeout=120)
        if status:
            raise Problem(f"the branch is pushed, but there is no pull request: {output.strip()}")
        job.save(pr=output.strip().splitlines()[-1])
    job.save(status="published")
    say(f"\nPull request: {job.pr}")


def pull_request(job) -> str:
    """Only what was observed. What the agents could not settle is said too."""
    refused = {entry.get("id"): entry.get("why") for entry in job.answer["not_fixed"]}
    parts = [job.answer["summary"]]
    fixed = [finding for finding in job.findings if finding["id"] not in refused]
    for heading, some in (
        ("What it fixes", [finding for finding in fixed if "round" not in finding]),
        ("Found on the way, and fixed too", [finding for finding in fixed if "round" in finding]),
    ):
        if some:
            parts.append(f"## {heading}\n\n" + "\n".join(map(describe, some)))
    if job.note:
        parts.append(f"Asked for: {job.note}")
    proof = []
    for gate in job.gates:
        shown = [line.strip() for line in gate["detail"].splitlines() if line.strip()] or ["passed"]
        proof += [f"- **{gate['name']}**: {shown[0] if gate['name'] == 'scope' else shown[-1]}"]
        if gate["name"] in ("self-test", "findings"):
            proof += [f"  - {line}" for line in shown[:-1]]
    changed = bench.changed_labs(job)
    proof += [f"- **a student**: an agent who saw only the task {'solved' if job.solved[lab] else 'could not solve'} {lab}" for lab in changed if lab in job.solved]
    parts.append("## Proof\n\n" + "\n".join(proof))
    if refused:
        parts.append("## Not fixed, and why\n\n" + "\n".join(
            f"- {describe(finding)}\n  - {refused[finding['id']]}" for finding in job.findings if finding["id"] in refused))
    if job.remarks:
        parts.append("## Still open\n\nOther agents said this about the change:\n\n" + "\n".join(map(describe, job.remarks)))
    by = f"{job.agent} ({job.model})" if job.model else job.agent
    parts.append(f"---\n\nMade by `./lab agent {job.kind} {job.objective}` with {by}, in {job.rounds} round{'s' * (job.rounds != 1)}. No person has read it yet.")
    return "\n\n".join(part for part in parts if part) + "\n"


def indent(text) -> str:
    return "\n".join(f"        {line}" for line in text.splitlines())


def every_job() -> list[Job]:
    return [Job.load(file.parent) for file in sorted(bench.jobs_folder().glob("*/job.json"), key=lambda file: file.stat().st_ctime)]


def cmd_jobs(options) -> None:
    for job in every_job():
        about_it = job.pr or job.answer.get("title") or f"{len(valid(job.findings))} findings"
        say(f"{job.id:32} {job.status:14} {job.agent:12} {about_it}")


def cmd_show(options) -> None:
    job = Job.load(bench.jobs_folder() / options.job)
    say(f"{job.id}: {job.status}, {job.agent} {job.model}, {job.calls} calls" + (f", ${job.cost:.2f}" if job.cost else ""))
    say(f"Files: {job.folder}")
    show_findings(job.findings)
    if job.branch and job.answer:
        say("\n" + pull_request(job))


def cmd_drop(options) -> None:
    for name in options.job:
        job = Job.load(bench.jobs_folder() / name)
        Bench(job).close()
        if job.branch:
            git(bench.REPO, "worktree", "remove", "--force", job.tree)
            git(bench.REPO, "branch", "-q", "-D", job.branch)
        shutil.rmtree(job.folder)
        say(f"Removed {job.id}" + (f"; its pull request is still there: {job.pr}" if job.pr else ""))


def parse(arguments) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog=COMMAND, description="Local agents that work on the course. AGENTS.md explains it.")
    commands = parser.add_subparsers(dest="command", required=True, metavar="command")

    def add(name, function, text, *, targets=False, agent=False, edits=False, job=None):
        command = commands.add_parser(name, help=text, description=text)
        command.set_defaults(function=function)
        if targets:
            command.add_argument("targets", nargs="+", metavar="objective", help="103.7, a topic (103), or the name of a lab")
        if job:
            command.add_argument("job", nargs=job)
        if agent:
            command.add_argument("--agent", help="an entry of agents.toml")
            command.add_argument("--model")
            command.add_argument("--note", default="", help="what you want to add to its brief")
        if edits:
            command.add_argument("--rounds", type=int, default=3, help="how often the agent may try (default: 3)")
            command.add_argument("--quick", action="store_true", help="only the gates, and no other agents to test and read the change")
            command.add_argument("--pr", action="store_true", help="open a draft pull request when it is ready")
        return command

    add("review", cmd_review, "look for problems in the notes, questions and labs of an objective", targets=True, agent=True)
    add("test", cmd_test, "do its labs as a student who sees only the task, and try to fool the checks", targets=True, agent=True)
    improve = add("improve", cmd_improve, "fix what a review and a test find, on a branch of its own", targets=True, agent=True, edits=True)
    improve.add_argument("--from", dest="source", action="append", metavar="job", help="fix the findings of this job (may be repeated)")
    expand = add("expand", cmd_expand, "add a lab for an objective, on a branch of its own", targets=True, agent=True, edits=True)
    for command in (improve, expand):
        command.add_argument("--base", default="origin/main", help="what to start from (default: origin/main)")
    add("again", cmd_again, "another round on a change that exists", job=None, edits=True).add_argument("job")
    commands.choices["again"].add_argument("note", help="what to do")
    add("pr", cmd_pr, "push a change that is ready, and open a draft pull request", job=None).add_argument("job")
    add("jobs", cmd_jobs, "list the jobs")
    add("show", cmd_show, "what a job found, or did").add_argument("job")
    add("drop", cmd_drop, "remove jobs, with their files and local branches", job="+")
    return parser.parse_args(arguments or ["--help"])


def main(arguments) -> int:
    if arguments[:1] == ["serve"]:
        import server

        server.serve(*arguments[1:])
        return 0
    options = parse(["--help"] if arguments[:1] == ["help"] else arguments)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))  # so that a job cleans up after itself
    try:
        if "targets" not in options:
            options.function(options)
            return 0
        work = [(target, objective) for target in options.targets for objective in objectives_of(target)]
    except Problem as problem:
        print(f"lab agent: {problem}", file=sys.stderr)
        return 1
    failed = 0
    for target, objective in work:
        try:
            options.target = target
            options.function(options, objective)
        except Problem as problem:
            print(f"lab agent: {objective}: {problem}", file=sys.stderr)
            failed = 1
    return failed


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        sys.exit(130)
