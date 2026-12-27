"""A model on your own computer takes the course: it answers the questions and does the labs.

`./lab pupil` runs it. The model only writes text. This program shows it the task and the pages that
fit it, runs the script it wrote in a practice machine without internet, and lets check.sh decide.
It has a fixed number of steps, and the model cannot ask for more. Every try goes into a database.
It needs Podman, Python 3.11 or later, and a server with a model: Ollama, or llama.cpp's.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import dataclasses
import datetime
import hashlib
import json
import os
import random
import re
import secrets
import shutil
import signal
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import bench
from bench import COURSE, Bench, Job, Problem, all_labs
from shelf import Records, Shelf, UnknownRun, write_skills
from workbook import TIMES, cmd_dataset, cmd_exercises

sys.path.insert(0, str(COURSE / "quiz"))
import quiz  # noqa: E402

COMMAND = f"{os.environ.get('LPIC1_COMMAND', './lab')} pupil"
OUTPUT = 3000  # characters of what a script printed that go back to the model
SECONDS = 60  # for one script; every solution of the course needs less
WORKERS = 12  # labs at a time, while the model answers as many questions as its server can take
WARM, HOT = 0.3, 0.7  # temperature of a first script, and of one that corrects it

FACTS = {
    "debian": "a container with Debian 13 and systemd",
    "rocky": "a container with Rocky Linux 10 and systemd",
    "suse": "a container with openSUSE Leap 16.0 and systemd",
    "vm": "a virtual machine with Debian 13 and systemd",
}

ADMINISTRATOR = """You administer a Linux machine: {facts}. You get a task, and reply with one Bash script in a ```bash block that does all of it.

The script runs as the user student, in the home directory /home/student. sudo needs no password, and is needed for everything that belongs to root. Nobody sits in front of the machine: a command that asks a question, opens an editor or shows a menu fails. The machine has no internet."""

LOOK = """Before you do the task, look at the machine. Reply with one short Bash script that changes nothing and prints what you need to know for the task: the files it names, their contents, the state of the services, users or disks it is about."""

DO = "Now do the task. Reply with the script."

PRINTED = """It ended with status {status} and printed:

```
{output}
```

"""

AGAIN = """Your script ended with status {status} and printed:

```
{output}
```

The check of the task says:

```
{verdict}
```

The machine is as your script left it. Find out from this what went wrong, and reply with one script that does what is still missing."""

EXAMINEE = "You take an exam about the administration of Linux. Reply with JSON only."


# --- the model ----------------------------------------------------------------------------------


@dataclasses.dataclass
class Model:
    """A model that a server on this computer has."""

    name: str
    url: str
    api: str = "ollama"  # or "openai", which llama.cpp's server speaks
    window: int = 16384
    think: bool = False
    at_once: int = 1  # how many questions the server can take at a time
    digest: str = ""

    def __post_init__(self):
        self.url = self.url.rstrip("/")
        self.turn = threading.BoundedSemaphore(self.at_once)

    def http(self, path, body=None, timeout=30) -> dict:
        request = urllib.request.Request(
            self.url + path, data=None if body is None else json.dumps(body).encode(), headers={"content-type": "application/json"}
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as reply:
                return json.loads(reply.read())
        except urllib.error.HTTPError as error:
            raise Problem(f"the model's server says {error.code}: {error.read().decode(errors='replace')[:300]}") from None
        except OSError as error:
            raise Problem(f"no model server answers at {self.url} ({error}). Start it first") from None

    def meet(self, wanted="") -> None:
        """Makes sure that the server has the model, and exactly the one that was asked for."""
        if self.api == "ollama":
            served = {entry["name"]: entry["digest"] for entry in self.http("/api/tags")["models"]}
            digest = served.get(self.name) or served.get(f"{self.name}:latest")
            if not digest:
                raise Problem(f"the server has no model '{self.name}'; it has: {', '.join(sorted(served))}")
            self.digest = f"sha256:{digest}"
        else:
            served = [entry["id"] for entry in self.http("/v1/models")["data"]]
            if self.name not in served:
                raise Problem(f"the server has no model '{self.name}'; it has: {', '.join(served)}")
        if wanted and wanted != self.digest:
            raise Problem(f"the server has {self.name} with the digest {self.digest or 'unknown'}, and not {wanted}")

    def say(self, messages, *, form=None, temperature=0.0, seed=1, limit=2048) -> dict:
        """The model's reply, with its tokens and seconds."""
        limit = limit + 6000 if self.think else limit
        with self.turn:
            begin = time.monotonic()
            if self.api == "ollama":
                options = {"temperature": temperature, "seed": seed, "num_ctx": self.window, "num_predict": limit}
                body = {"model": self.name, "messages": messages, "stream": False, "think": self.think, "options": options}
                reply = self.http("/api/chat", body | ({"format": form} if form else {}), timeout=600)
                text, read, written = reply["message"]["content"], reply.get("prompt_eval_count", 0), reply.get("eval_count", 0)
                whole = reply.get("done_reason") != "length"
            else:
                body = {"model": self.name, "messages": messages, "temperature": temperature, "seed": seed, "max_tokens": limit,
                        "chat_template_kwargs": {"enable_thinking": self.think}}
                if form:
                    body["response_format"] = {"type": "json_schema", "json_schema": {"name": "answer", "schema": form}}
                reply = self.http("/v1/chat/completions", body, timeout=600)
                text, whole = reply["choices"][0]["message"]["content"] or "", reply["choices"][0]["finish_reason"] != "length"
                read, written = reply["usage"]["prompt_tokens"], reply["usage"]["completion_tokens"]
        text = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
        return {"text": text, "whole": whole, "tokens_in": read, "tokens_out": written, "seconds": time.monotonic() - begin}


def script_in(text) -> str:
    """The last Bash block of a reply, or all of it when it has no block."""
    blocks = re.findall(r"```(?:bash|sh|shell)?[ \t]*\n(.*?)(?:\n```|\Z)", text, flags=re.S)
    return (blocks[-1] if blocks else text).strip()


def short(text, limit=OUTPUT) -> str:
    text = text.strip()
    if len(text) <= limit:
        return text or "(nothing)"
    return f"{text[: limit // 2]}\n[... {len(text) - limit} characters left out ...]\n{text[-limit // 2 :]}"


# --- labs ---------------------------------------------------------------------------------------


def part_of(objective) -> str:
    """Odd objectives are for tuning. Nobody tunes on the even ones: they say what the tuning was worth."""
    return "dev" if int(objective.split("-")[0].split(".")[1]) % 2 else "test"


def head(lab, course=COURSE) -> str:
    return Path(course, "labs", lab, "task.md").read_text().split("---\n", 2)[1]


def task_of(lab, course=COURSE) -> str:
    """The text of the task, without the objective: that would tell which page to read, and nobody has it in real life."""
    text = Path(course, "labs", lab, "task.md").read_text().split("---\n", 2)[2]
    return re.sub(r"\nObjective [\d.]+\n", "", text).strip()


def labs_for(names, part) -> list[str]:
    """The labs that need no internet: a script that nobody has read does not get it."""
    labs = [lab for lab in all_labs(COURSE) if "internet: yes" not in head(lab)]
    if names:
        chosen = [lab for lab in labs if any(lab.startswith(name) for name in names)]
        if not chosen:
            raise Problem(f"no lab without internet matches {', '.join(names)}")
        return chosen
    return [lab for lab in labs if part in ("all", part_of(lab))]


def points(verdict) -> tuple[set, set]:
    """What a check calls right, and what it calls missing."""
    said = re.findall(r"^ *(ok|missing) +(.+)$", verdict, flags=re.M)
    return {what for word, what in said if word == "ok"}, {what for word, what in said if word == "missing"}


def attempt(model, folder, lab, *, course=COURSE, pages="", look=False, tries=3, seed=1):
    """Has the model do a lab, and yields every step: what it was told, what it wrote, what came of it."""
    folder.mkdir(parents=True)
    machines = Bench(Job(str(folder), "pupil", lab.split("-")[0], "pupil", model.name, course=str(course)), internet=False, seconds=SECONDS)
    try:
        status, said = machines.start(lab)
        if status:
            raise Problem(f"{lab} did not start:\n{short(said)}")
        machine, task = machines.machine_of(lab), task_of(lab, course)
        open_points = points(machines.check(lab)[1])[1]
        facts = FACTS[machine]
        messages = [{"role": "system", "content": ADMINISTRATOR.format(facts=facts) + (f"\n\n{pages(task)}" if pages else "")}]

        def turn(words, heat, number, limit=2048):
            """One question, one script, and what it printed."""
            messages.append({"role": "user", "content": words})
            asked, reply = json.dumps(messages), model.say(messages, temperature=heat, seed=seed + number, limit=limit)
            script = script_in(reply["text"])
            messages.append({"role": "assistant", "content": f"```bash\n{script}\n```"})
            status, output = machines.run(f"set +e\n{script}\n", machine=machine)
            return status, output, {"messages": asked, "script": script, "output": output} | reply

        first = f"The task:\n\n{task}\n\n"
        if look:
            status, output, step = turn(first + LOOK, 0, 0, limit=600)
            yield step | {"number": 0, "verdict": "", "passed": False, "done": 0, "points": len(open_points)}
            first = PRINTED.format(status=status, output=short(output))
        verdict = ""
        for number in range(1, tries + 1):
            if number == 1:
                words, heat = first + DO, WARM
            else:  # with little chance, a small model writes the script that just failed once more
                words, heat = AGAIN.format(status=status, output=short(output), verdict=short(verdict, 1500)), HOT
            status, output, step = turn(words, heat, number - 1)
            missing, verdict = machines.check(lab)
            verdict = verdict.split("\nNot there yet.")[0].strip()
            right, wrong = points(verdict)
            yield step | {"number": number, "verdict": verdict, "passed": missing == 0,
                          "done": len(open_points & right), "points": len(open_points)}
            if missing == 0 or not right | wrong:  # without any verdict, the script broke the machine itself
                return
    finally:
        machines.close()
        shutil.rmtree(folder, ignore_errors=True)


# --- questions ----------------------------------------------------------------------------------


def questions_for(part) -> dict:
    """{"103.7/2": question}: the number counts the questions about an objective."""
    found, count = {}, {}
    for exam in ("101", "102"):
        for question in quiz.load_questions(exam):
            objective = question["objective"]
            count[objective] = count.get(objective, 0) + 1
            if part in ("all", part_of(objective)):
                found[f"{objective}/{count[objective]}"] = question
    return found


def answer(model, question, pages=None) -> dict:
    if "fill" in question:
        words = f"{question['ask']}\n\nGive only the word, command or path that is asked for."
        form = {"type": "object", "properties": {"answer": {"type": "string"}}, "required": ["answer"]}
        options = []
    else:
        options = question["right"] + question["wrong"]
        random.Random(question["ask"]).shuffle(options)  # always in the same order
        letters = "ABCDEFGH"[: len(options)]
        count = len(question["right"])
        listed = "\n".join(f"{letter}. {option}" for letter, option in zip(letters, options, strict=True))
        words = f"{question['ask']}\n\n{listed}\n\n" + (f"Exactly {count} of them are right." if count > 1 else "One of them is right.")
        form = {"type": "object", "required": ["answer"], "properties": {"answer": {
            "type": "array", "items": {"type": "string", "enum": list(letters)}, "minItems": count, "maxItems": count}}}
    system = EXAMINEE + (f"\n\n{pages(words)}" if pages else "")
    messages = [{"role": "system", "content": system}, {"role": "user", "content": words}]
    reply = model.say(messages, form=form, limit=200)
    try:
        given = json.loads(reply["text"])["answer"]
    except (ValueError, KeyError, TypeError):
        given = ""
    if options:
        said = "; ".join(options[ord(letter) - ord("A")] for letter in given if letter in letters)
        passed = {options[ord(letter) - ord("A")] for letter in given if letter in letters} == set(question["right"])
    else:
        said, passed = str(given), quiz.normal(str(given)) in question["fill"]
    return {"number": 1, "messages": json.dumps(messages), "script": "", "output": said, "verdict": "", "passed": passed, "done": int(passed), "points": 1} | reply


# --- runs ---------------------------------------------------------------------------------------


def harness_version(course=COURSE) -> str:
    """Changes with every file that can change a result."""
    files = [COURSE / "agents" / name for name in ("pupil.py", "shelf.py")]
    for folder in ("labs", "quiz", "notes"):
        files += sorted(path for path in (course / folder).rglob("*") if path.is_file() and "__pycache__" not in path.parts)
    total = hashlib.sha256()
    for path in [course / "README.md", *files]:
        total.update(f"{path.name}\0".encode() + path.read_bytes())
    return total.hexdigest()[:12]


def new_run(kind, options, records, course=COURSE) -> str:
    run = f"{kind}-{datetime.datetime.now():%m%d-%H%M}-{secrets.token_hex(2)}"
    settings = {key: getattr(options, key) for key in ("part", "read", "look", "tries", "repeat", "think", "seed") if hasattr(options, key)}
    if getattr(options, "names", None):
        settings["names"] = options.names
    records.begin(run, kind, options.model, settings, harness_version(course))
    return run


def quietly(options):
    return (lambda text="": print(text, file=sys.stderr, flush=True)) if options.json else (lambda text="": print(text, flush=True))


def cmd_labs(options, records) -> int:
    run = new_run("labs", options, records)
    do_labs(options, records, {run: COURSE})
    return conclude(run, options, records)


def do_labs(options, records, runs) -> None:
    """Has the model do the labs of one or more copies of the course: {run: its lpic-1/}, side by side."""
    say, labs = quietly(options), labs_for(options.names, options.part)
    say(f"{', '.join(runs)}: {options.model.name} does {len(labs)} labs" + (f", {options.repeat} times" if options.repeat > 1 else ""))
    folder = bench.jobs_folder() / list(runs)[0]
    end_with(folder)
    shelves = {run: Shelf(course).pages if options.read else None for run, course in runs.items()}

    def one(work):
        lab, time, run = work
        item = f"{lab}#{time}" if options.repeat > 1 else lab
        place = folder / f"{folder.name}-{lab}-{time}-{list(runs).index(run)}"
        for step in attempt(options.model, place, lab, course=runs[run], pages=shelves[run], look=options.look, tries=options.tries,
                            seed=options.seed + 10 * time):
            records.add(run, item, step)
        say(f"  {'passed' if step['passed'] else 'FAILED'}  {item}  ({step['done']} of {step['points']}, try {step['number']})")

    try:
        together(one, [(lab, time, run) for time in range(options.repeat) for lab in labs for run in runs])
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def cmd_compare(options, records) -> int:
    """Is the course better with your changes? The same labs, with the committed course and with yours."""
    with tempfile.TemporaryDirectory(prefix="lpic1-") as place:
        packed = subprocess.run(["git", "-C", str(COURSE), "archive", options.since, "."], capture_output=True, check=False)
        if packed.returncode:
            raise Problem(f"git archive {options.since}: {packed.stderr.decode().strip()}")
        subprocess.run(["tar", "-x", "-C", place], input=packed.stdout, check=True)
        before, after = new_run("before", options, records, Path(place)), new_run("after", options, records)
        do_labs(options, records, {before: Path(place), after: COURSE})
    records.end(before)
    records.end(after)
    if options.json:
        print(json.dumps(difference(records, before, after) | {"before": before, "after": after}, indent=2))
        return 0
    print()
    table(records, [before, after])
    changes(records, before, after)
    return 0


def cmd_quiz(options, records) -> int:
    questions = questions_for(options.part)
    pages = Shelf(COURSE).pages if options.read else None
    run = new_run("quiz", options, records)
    quietly(options)(f"{run}: {options.model.name} answers {len(questions)} questions")
    together(lambda name: records.add(run, name, answer(options.model, questions[name], pages)), questions, options.model.at_once)
    return conclude(run, options, records)


def end_with(folder) -> None:
    """From now on, a stop removes the machines of this run at once, although its threads wait for the model."""
    def stop(number, _):
        bench.STOPPED.set()
        while bench.RUNNING:
            for process in list(bench.RUNNING):
                bench.stop(process)
        bench.sweep(f"lpic1-{folder.name}")
        shutil.rmtree(folder, ignore_errors=True)
        os._exit(128 + number)

    for number in (signal.SIGTERM, signal.SIGINT):
        signal.signal(number, stop)


def together(work, items, workers=WORKERS) -> None:
    """Runs the work for all items, some at a time. The first problem ends it, after the others stopped."""
    with concurrent.futures.ThreadPoolExecutor(workers) as pool:
        jobs = [pool.submit(work, item) for item in items]
        try:
            for job in concurrent.futures.as_completed(jobs):
                job.result()
        except BaseException:
            for job in jobs:
                job.cancel()
            raise


def conclude(run, options, records) -> int:
    records.end(run)
    result = records.result(run)
    if options.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print()
        table(records, [run])
    return 0


def table(records, runs) -> None:
    lines = [("run", "model", "part", "reads", "look", "first try", "passed", "of", "work done", "minutes", "tokens")]
    for run in runs:
        result = records.result(run)
        settings, items = result["settings"], result["items"]
        shares = share_by_name(items)
        done = sum(shares.values()) / max(len(shares), 1)
        first = sum(item["passed"] and item["tries"] == 1 for item in items)
        lines.append((
            run, result["model"] + (" (thinks)" if settings.get("think") else ""), ",".join(settings.get("names") or [settings.get("part", "")]),
            "yes" if settings.get("read") else "-", "yes" if settings.get("look") else "-", first, sum(item["passed"] for item in items), len(items),
            f"{done:.0%}", f"{result['seconds'] / 60:.1f}", sum(item["tokens_in"] + item["tokens_out"] for item in items),
        ))
    widths = [max(len(str(line[column])) for line in lines) for column in range(len(lines[0]))]
    for line in lines:
        print("  ".join(str(cell).ljust(width) for cell, width in zip(line, widths, strict=True)).rstrip())


def share_by_name(items) -> dict:
    """{lab: how much of its work was done, over all the times it was tried}"""
    shares = {}
    for item in items:
        shares.setdefault(item["id"].partition("#")[0], []).append(item["done"] / item["points"] if item["points"] else 0)
    return {name: sum(all_of) / len(all_of) for name, all_of in shares.items()}


def difference(records, before, after) -> dict:
    """How much more of the work was done, how sure that is, and lab by lab. Counts what both runs did."""
    old, new = ({item["id"]: item["done"] / max(item["points"], 1) for item in records.result(run)["items"]} for run in (before, after))
    steps = [new[name] - old[name] for name in old.keys() & new.keys()]
    if not steps:
        raise Problem(f"{before} and {after} have nothing in common")
    labs = [share_by_name(records.result(run)["items"]) for run in (before, after)]
    return {
        "gain": sum(steps) / len(steps),
        "error": statistics.stdev(steps) / len(steps) ** 0.5 if len(steps) > 1 else 1.0,
        "labs": {name: [labs[0][name], labs[1][name]] for name in sorted(labs[0].keys() & labs[1].keys())},
    }


def changes(records, before, after) -> None:
    found = difference(records, before, after)
    # Two standard errors: outside of them, chance is an unlikely reason.
    print(f"\nwork done: {found['gain']:+.0%}, give or take {2 * found['error']:.0%}. Lab by lab:")
    for name, (old, new) in sorted(found["labs"].items(), key=lambda one: one[1][0] - one[1][1]):
        print(f"  {old:4.0%} -> {new:4.0%}  {name}")


def cmd_report(options, records) -> int:
    runs = options.runs or records.runs(("labs", "quiz"))
    if not runs:
        print(f"No runs yet. Start with {COMMAND} quiz")
        return 0
    table(records, runs)
    if len(options.runs or []) == 2:
        changes(records, *options.runs)
    return 0


def cmd_gaps(options, records) -> int:
    """What the reader of the right page still gets wrong: where the notes, a task or a check may need a change."""
    missed, times = {}, {}
    for run in options.runs:
        for step in records.last_tries(run):
            lab = step["item"].partition("#")[0]
            times[lab] = times.get(lab, 0) + 1
            for what in points(step["verdict"])[1]:
                missed.setdefault(lab, {}).setdefault(what, []).append(f"{run} {step['item']}")
    for lab in sorted(missed):
        print(f"\n{lab}  (done {times[lab]} times)")
        for what, where in sorted(missed[lab].items(), key=lambda one: -len(one[1])):
            print(f"  missing {len(where)} times  {what}")
    print(f"\nWhat it wrote: {COMMAND} show <run> <lab>")
    return 0


def cmd_show(options, records) -> int:
    steps = records.steps(options.run, options.item)
    if not steps:
        raise Problem(f"nothing about '{options.item}' in {options.run}")
    print(json.loads(steps[0]["messages"])[-1]["content"])
    for step in steps:
        print(f"\n=== {'look' if not step['number'] else 'try'} {step['number'] or ''} ({'passed' if step['passed'] else 'not passed'})\n")
        print(step["script"] or step["reply"])
        print(f"\n--- printed\n{short(step['output'])}\n--- check\n{step['verdict']}")
    return 0


def cmd_skills(options, records) -> int:
    for folder in write_skills(COURSE, options.folder.expanduser()):
        print(folder)
    return 0


def the_model(options) -> Model:
    model = Model(options.model, options.url, options.api, options.window, options.think, options.at_once)
    model.meet(options.digest)
    return model


def main(arguments=None) -> int:
    parser = argparse.ArgumentParser(prog=COMMAND, description="A model on your own computer takes the course.")
    commands = parser.add_subparsers(dest="command", required=True, metavar="command")
    asks = argparse.ArgumentParser(add_help=False)
    asks.add_argument("--model", default=os.environ.get("LPIC1_MODEL", "qwen3:8b"), help="its name at the server (%(default)s)")
    asks.add_argument("--url", default=os.environ.get("LPIC1_MODEL_URL", "http://127.0.0.1:11434"), help="the server (%(default)s)")
    asks.add_argument("--api", choices=("ollama", "openai"), default="ollama", help="what the server speaks; llama.cpp's speaks openai")
    asks.add_argument("--digest", default="", help="refuse any other version of the model")
    asks.add_argument("--window", type=int, default=16384, help="tokens of context (%(default)s)")
    asks.add_argument("--think", action="store_true", help="let the model think first: slower")
    asks.add_argument("--at-once", type=int, default=1, help="questions the server can take at a time (%(default)s)")
    asks.add_argument("--seed", type=int, default=1, help="another number gives other answers")
    asks.add_argument("--json", action="store_true", help="the result as JSON, for a program")
    studies = argparse.ArgumentParser(add_help=False)
    studies.add_argument("--part", choices=("dev", "test", "all"), default="dev", help="dev: odd objectives, for tuning; test: even ones")
    book = argparse.ArgumentParser(add_help=False)
    book.add_argument("--read", action="store_true", help="open book: the section of the notes that fits goes into the prompt")

    labs = commands.add_parser("labs", parents=[asks, studies, book], help="does the labs; the check decides")
    labs.add_argument("names", nargs="*", metavar="lab", help="only these (103.7, 104); default: all of the part")
    labs.add_argument("--look", action="store_true", help="let it look at the machine first")
    labs.add_argument("--repeat", type=int, default=1, help="do every lab so many times: one time says little (%(default)s)")
    labs.add_argument("--tries", type=int, default=3, help="scripts per lab; it sees what the check said (%(default)s)")
    labs.set_defaults(run_it=cmd_labs)
    compare = commands.add_parser("compare", parents=[asks, studies], help="is the course better with your changes? Before you commit them")
    compare.add_argument("names", nargs="*", metavar="lab", help="the labs whose notes or task you changed; default: all of the part")
    compare.add_argument("--since", default="HEAD", metavar="COMMIT", help="compare with the course of this commit (%(default)s)")
    compare.add_argument("--repeat", type=int, default=6, help="how many times each lab (%(default)s)")
    compare.set_defaults(run_it=cmd_compare, look=False, tries=1, read=True)
    questions = commands.add_parser("quiz", parents=[asks, studies, book], help="answers the questions")
    questions.set_defaults(run_it=cmd_quiz)
    report = commands.add_parser("report", help="all runs side by side; two runs: what changed between them")
    report.add_argument("runs", nargs="*", metavar="run")
    report.set_defaults(run_it=cmd_report)
    gaps = commands.add_parser("gaps", help="what it still gets wrong after its last try, lab by lab")
    gaps.add_argument("runs", nargs="+", metavar="run")
    gaps.set_defaults(run_it=cmd_gaps)
    show = commands.add_parser("show", help="what the model wrote for a lab or question, and what came of it")
    show.add_argument("run")
    show.add_argument("item")
    show.set_defaults(run_it=cmd_show)

    skills = commands.add_parser("skills", help="write the notes as skills for coding agents, one for each topic")
    skills.add_argument("folder", type=Path, help="for example ~/.claude/skills or .opencode/skills")
    skills.set_defaults(run_it=cmd_skills)
    exercises = commands.add_parser("exercises", parents=[asks], help="writes exercises, does them, and keeps what a machine verified")
    exercises.add_argument("--count", type=int, default=20, help=f"how many; each is done {TIMES} times (%(default)s)")
    exercises.add_argument("--workers", type=int, default=WORKERS, help="how many at a time (%(default)s)")
    exercises.set_defaults(run_it=cmd_exercises)
    dataset = commands.add_parser("dataset", help="a dataset for training from the exercises that were solved")
    dataset.add_argument("name")
    dataset.add_argument("runs", nargs="*", metavar="run", help="default: all runs of exercises")
    dataset.add_argument("--skip-easy", action="store_true", help="leave out what was solved every time")
    dataset.add_argument("--author", action="append", required=True, metavar="NAME=DIGEST", help="a model that wrote them; repeat it for each")
    dataset.add_argument("--licence", required=True, help="the licence of these models")
    dataset.set_defaults(run_it=cmd_dataset)

    options = parser.parse_args(arguments)
    records = Records(bench.jobs_folder() / "pupil.db")
    try:
        if hasattr(options, "model"):
            options.model = the_model(options)
        return options.run_it(options, records)
    except Problem as problem:
        print(f"pupil: {problem}", file=sys.stderr)
        return 2
    except UnknownRun as run:
        print(f"pupil: no run '{run}'. All of them: {COMMAND} report", file=sys.stderr)
        return 2
    finally:
        records.close()


if __name__ == "__main__":
    sys.exit(main())
