"""Exercises that a model writes for itself, and the dataset of those it solved.

The model gets a command or file from LPI's list and writes a task, a setup and a check. Then it does the
task a few times, each time in a fresh machine. What counts is what the machine says: the setup has to run,
the check has to fail before the work and pass after it. Nothing of the course goes into an example, no
person's text does, and no text of a model on somebody else's computer.
"""

from __future__ import annotations

import collections
import datetime
import hashlib
import json
import random
import re
import shutil
import tomllib
from pathlib import Path

import bench
from bench import COURSE, Bench, Job, Problem, execute

SETTER = """Write a small practice exercise for an administrator of Linux. It runs in a fresh machine with Debian 13 and without internet. The user student is already there, with the home directory /home/student, and may use sudo without a password. The exercise has to be about `{seed}`{also}, and to change something: files, users, permissions, settings or services.

Reply in this form, with exactly two code blocks:

TASK: what the result has to be, in one to four sentences. Name every file, user, value and text exactly, so that only one result is right. Do not say which commands to use.

SETUP:
```bash
# runs as root before the exercise: creates only what the task needs and a fresh machine does not have, and does none of the task itself
```

CHECK:
```bash
# runs as root after the exercise: looks at the result, and ends with exit 0 if everything is right, or else with exit 1
```"""

REPAIR = """A machine tried your exercise, and {why}:

```
{said}
```

Write the whole exercise again, in the same form, so that this does not happen."""

SOLVER = "{task}\n\nReply with one Bash script in a ```bash block. It runs as the user student, sudo needs no password, and nobody is there to answer a question."

DRAFTS = 3  # versions of an exercise: the machine says what is wrong with one, and the model writes the next
TIMES = 4  # solutions for each exercise
WAYS = 2  # so many of the right ones become examples, the shortest first
SPAN = 8  # so many words in a row that also stand in the course make an example a copy
SECRETS = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY|\bgh[pousr]_\w{20,}|\bhf_\w{20,}|\bsk-[\w-]{20,}|\bAKIA[0-9A-Z]{16}\b|\bxox[abp]-[\w-]{10,}|\beyJ[\w-]{20,}\."
)


def seeds() -> list[tuple[str, str]]:
    """(objective, command or file) of the odd objectives. The even ones judge what training was worth."""
    listed = tomllib.loads(Path(COURSE, "objectives.toml").read_text())
    return [
        (f"{topic}.{number}", term)
        for topic, objectives in listed.items()
        for number, objective in objectives.items()
        if isinstance(objective, dict)
        for term in objective["terms"]
        if re.fullmatch(r"[/~.\w-]+", term)
    ]


def parse(reply) -> dict | None:
    """The task, the setup and the check of a reply, if it has all three."""
    blocks = re.findall(r"```(?:bash|sh)?[ \t]*\n(.*?)\n```", reply, flags=re.S)
    task = re.search(r"TASK:\W*(.+?)\s*\**SETUP", reply, flags=re.S)
    if len(blocks) != 2 or not task or not re.search(r"\bexit 1\b|\|\||&&|^set -e|\btest\b|\[", blocks[1], flags=re.M):
        return None
    return {"task": task[1].strip().strip("*").strip(), "setup": blocks[0].strip(), "check": blocks[1].strip()}


def fresh(machines, exercise) -> tuple[str, str]:
    """A new machine with the exercise set up. What is wrong with it, and what did the machine say? The check has to fail."""
    machines.close()
    status, said = machines.lab("up", "debian")
    if status:
        raise Problem(f"no machine: {said[-400:]}")
    status, said = machines.run(exercise["setup"], user="root")
    if status:
        return "the setup fails", said
    for _ in range(2):  # twice, because a check may do the work itself
        status, said = machines.run(exercise["check"], user="root")
        if status == 0:
            return "the check passes before the work", said
    return "", ""


def work_through(model, folder, objective, seed, also, number, solve=TIMES):
    """One exercise from its seed to its solutions. Returns what became of it."""
    from pupil import SECONDS, script_in

    also = f", together with `{also}`" if also else ""
    asked = [{"role": "user", "content": SETTER.format(seed=seed, also=also)}]
    found = {"objective": objective, "seed": seed, "state": "no exercise", "said": "", "tries": []}
    folder.mkdir(parents=True)
    machines = Bench(Job(str(folder), "pupil", objective, "pupil", model.name), internet=False, seconds=SECONDS)
    try:
        for draft in range(DRAFTS):
            reply = model.say(asked, temperature=0.9, seed=number + draft, limit=1200)["text"]
            exercise = parse(reply)
            if not exercise:
                return found
            why, said = fresh(machines, exercise)
            found |= exercise | {"state": why, "said": said[-500:], "drafts": draft + 1}
            if not why:
                break
            asked += [{"role": "assistant", "content": reply}, {"role": "user", "content": REPAIR.format(why=why, said=said[-500:].strip())}]
        if why:
            return found
        for time in range(solve):
            if time:  # the first one gets the machine that is ready
                fresh(machines, exercise)
            asked = [{"role": "user", "content": SOLVER.format(task=exercise["task"])}]
            script = script_in(model.say(asked, temperature=0.8, seed=number * 10 + time, limit=900)["text"])
            _, output = machines.run(f"set +e\n{script}\n")
            status, _ = machines.run(exercise["check"], user="root")
            found["tries"].append({"script": script, "output": output[-1000:], "passed": status == 0})
        return found | {"state": "solved" if any(one["passed"] for one in found["tries"]) else "never solved"}
    finally:
        machines.close()
        shutil.rmtree(folder, ignore_errors=True)


def cmd_exercises(options, records) -> int:
    from pupil import end_with, new_run, quietly, together

    say, chance = quietly(options), random.Random(options.seed)
    run = new_run("exercises", options, records)
    folder = bench.jobs_folder() / run
    end_with(folder)
    pool = [(objective, term) for objective, term in seeds() if int(objective.split(".")[1]) % 2]
    work = []
    for number in range(options.count):
        objective, seed = pool[chance.randrange(len(pool))]
        others = [term for one, term in pool if one == objective and term != seed]
        work.append((objective, seed, chance.choice([*others, "", ""]) if others else "", options.seed * 100_000 + number))
    states = collections.Counter()

    def one(item):
        objective, seed, also, number = item
        found = work_through(options.model, folder / f"{run}-{number}", objective, seed, also, number)
        states[found["state"]] += 1
        records.keep(run, number, found)
        if sum(states.values()) % 20 == 0:
            say(f"  {sum(states.values())} of {len(work)}: {dict(states)}")

    say(f"{run}: {options.model.name} writes {len(work)} exercises, and does each {TIMES} times")
    try:
        together(one, work, options.workers)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    records.end(run)
    say(f"{dict(states)}")
    return 0


# --- the dataset --------------------------------------------------------------------------------


def words(text) -> list[str]:
    return re.findall(r"[a-z0-9_./$-]+", text.lower())


def spans(text) -> set[tuple]:
    found = words(text)
    return {tuple(found[at : at + SPAN]) for at in range(len(found) - SPAN + 1)}


def course_spans() -> set[tuple]:
    """Every run of words in the course. None of them may be in an example: it would teach the exam's answers."""
    files = [COURSE / "README.md", *(COURSE / "notes").glob("*.md"), *(COURSE / "quiz").glob("*.toml"), *(COURSE / "labs").rglob("*")]
    return set().union(*(spans(file.read_text()) for file in files if file.is_file()))


def cmd_dataset(options, records) -> int:
    """Writes train.jsonl and its manifest from the exercises of these runs."""
    known, chosen, tasks, dropped = course_spans(), {}, set(), collections.Counter()
    runs = options.runs or records.runs(("exercises",))
    digests = dict(entry.split("=", 1) for entry in options.author)
    authors = {records.result(run)["model"] for run in runs}
    if authors != digests.keys():
        raise Problem(f"give the digest of each model that wrote these exercises: --author NAME=sha256:... for {', '.join(sorted(authors))}")
    for run in runs:
        for found in records.kept(run):
            if found["state"] != "solved":
                dropped[found["state"]] += 1
                continue
            solved = [one["script"] for one in found["tries"] if one["passed"]]
            # An exercise that everybody solves teaches little, and its check may let anything pass.
            if len(solved) == len(found["tries"]) and options.skip_easy:
                dropped["solved every time"] += 1
                continue
            about = frozenset(words(found["task"]))
            if about in tasks:
                dropped["a copy of another"] += 1
                continue
            tasks.add(about)
            for way, script in enumerate(sorted(set(solved), key=len)[:WAYS]):
                if SECRETS.search(f"{found['task']}\n{script}"):
                    dropped["looks like a secret"] += 1
                elif spans(found["task"]) & known or spans(script) & known:
                    dropped["also stands in the course"] += 1
                else:
                    chosen[f"{run}/{found['number']}/{way}"] = {"messages": [
                        {"role": "user", "content": found["task"]}, {"role": "assistant", "content": f"```bash\n{script}\n```"}]}
    if not chosen:
        raise Problem(f"no example is left: {dict(dropped)}")
    place = bench.jobs_folder() / "datasets" / options.name
    place.mkdir(parents=True, exist_ok=True)
    lines = "".join(json.dumps({"id": name} | example, ensure_ascii=False) + "\n" for name, example in sorted(chosen.items()))
    (place / "train.jsonl").write_text(lines)
    manifest = {
        "name": options.name, "made": f"{datetime.date.today()}", "sha256": hashlib.sha256(lines.encode()).hexdigest(),
        "examples": len(chosen), "exercises": len({name.rpartition("/")[0] for name in chosen}),
        "class": "C: written and solved by an open-weight model on this computer, and kept because a machine verified it",
        "authors": digests, "licence": options.licence,
        "seeds": "commands and files of the odd objectives in objectives.toml, which LPI publishes",
        "context": "the task alone: no notes, no system prompt",
        "runs": runs, "dropped": dict(dropped),
        "leakage": f"no {SPAN} words in a row that also stand in the labs, notes, questions or README", "secrets": f"none matches {SECRETS.pattern}",
        "code": execute(["git", "-C", COURSE, "rev-parse", "HEAD"])[1].strip(),
    }
    (place / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"{len(chosen)} examples in {place}/train.jsonl\ndropped: {dict(dropped)}")
    return 0
