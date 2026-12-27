"""A job for an agent: its files, its practice machines, and the gates its change has to pass.

Everything here is decided by programs, never by the agent. It needs only the standard library.
"""

from __future__ import annotations

import contextlib
import dataclasses
import fnmatch
import json
import os
import re
import shutil
import signal
import subprocess
import threading
from pathlib import Path

COURSE = Path(__file__).resolve().parent.parent  # this copy of lpic-1/, whose programs are trusted
REPO = COURSE.parent
SCRIPT_SECONDS = 300  # for one script in a machine
LAB_SECONDS = 1800  # for one call of ./lab, with a self-test of several labs or an image to build
MACHINES = ("debian", "rocky", "suse", "vm")

# What a job may change. Everything else decides whether the change is good, so it is off limits.
ALLOWED = {
    "improve": ("lpic-1/labs/{objective}-*/*", "lpic-1/notes/{topic}-*.md", "lpic-1/quiz/exam-{exam}.toml"),
    "expand": ("lpic-1/labs/{objective}-*/*", "lpic-1/notes/{topic}-*.md", "lpic-1/README.md"),
}


class Problem(Exception):
    """Something the person has to know, and that ends the job."""


def jobs_folder() -> Path:
    state = os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state"
    return Path(os.environ.get("LPIC1_AGENTS") or Path(state) / "bashos" / "lpic-1-agents")


RUNNING = set()  # the commands that run now, for whoever has to stop them all
STOPPED = threading.Event()  # from then on, only the main thread may start one: to clean up


def execute(command, *, stdin="", cwd=None, env=None, timeout=None) -> tuple[int, str]:
    """Runs a command with everything it starts, and returns its exit status and all its output."""
    if STOPPED.is_set() and threading.current_thread() is not threading.main_thread():
        raise Problem("stopped")
    try:
        process = subprocess.Popen(
            [str(part) for part in command], cwd=cwd, env=env, text=True, errors="replace", start_new_session=True,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        )
    except FileNotFoundError:
        raise Problem(f"{command[0]} is not installed, or not on the PATH") from None
    RUNNING.add(process)
    try:
        output, _ = process.communicate(stdin, timeout=timeout)
        return process.returncode, output
    except subprocess.TimeoutExpired:
        stop(process)
        return 124, f"stopped, because it took longer than {timeout} seconds"
    except BaseException:
        stop(process)
        raise
    finally:
        RUNNING.discard(process)


def stop(process) -> None:
    for end in (signal.SIGTERM, signal.SIGKILL):
        with contextlib.suppress(ProcessLookupError):
            os.killpg(process.pid, end)
        with contextlib.suppress(subprocess.TimeoutExpired):
            process.wait(10)
            return


def git(where, *arguments, stdin="") -> str:
    done = subprocess.run(["git", "-C", str(where), *arguments], input=stdin, capture_output=True, text=True, check=False)
    if done.returncode:
        raise Problem(f"git {arguments[0]}: {done.stderr.strip() or done.stdout.strip()}")
    return done.stdout


def all_labs(course) -> list[str]:
    return sorted(lab.name for lab in Path(course, "labs").iterdir() if lab.is_dir())


def labs_of(course, objective) -> list[str]:
    return [lab for lab in all_labs(course) if lab.startswith(f"{objective}-")]


# --- jobs ---------------------------------------------------------------------------------------


@dataclasses.dataclass
class Job:
    folder: str
    kind: str  # review, test, improve or expand
    objective: str
    agent: str
    model: str
    course: str = str(COURSE)  # the lpic-1/ it reads, or its own copy, which it changes
    note: str = ""
    status: str = "running"
    base: str = ""  # the commit it started from
    onto: str = ""  # the branch that its pull request goes to
    branch: str = ""
    commit: str = ""
    pr: str = ""
    rounds: int = 0
    calls: int = 0
    cost: float = 0
    answer: dict = dataclasses.field(default_factory=dict)  # what the agent says about its change
    findings: list = dataclasses.field(default_factory=list)  # what a review or test found, or what to improve
    gates: list = dataclasses.field(default_factory=list)  # the results of the last round
    remarks: list = dataclasses.field(default_factory=list)  # what the other agents say about the change
    solved: dict = dataclasses.field(default_factory=dict)  # lab -> did an agent solve it from the task alone?

    @property
    def id(self) -> str:
        return Path(self.folder).name

    @property
    def tree(self) -> Path:
        return Path(self.course).parent

    def save(self, **changes) -> None:
        for name, value in changes.items():
            setattr(self, name, value)
        file = Path(self.folder, "job.json")
        draft = file.with_suffix(".new")
        draft.write_text(json.dumps(dataclasses.asdict(self), indent=2, ensure_ascii=False) + "\n")
        draft.replace(file)

    @classmethod
    def load(cls, folder) -> Job:
        file = Path(folder, "job.json")
        if not file.is_file():
            raise Problem(f"no job '{Path(folder).name}'")
        return cls(**json.loads(file.read_text()))


# --- practice machines --------------------------------------------------------------------------


class Bench:
    """The practice machines of one job. The person's own machines have other names."""

    def __init__(self, job: Job, internet=True, seconds=SCRIPT_SECONDS):
        self.job = job
        self.name = f"lpic1-{job.id}"
        state = Path(job.folder, "lab")
        state.mkdir(exist_ok=True)
        # The prepared VM disk is large, so all jobs share the person's.
        cache = Path(os.environ.get("LPIC1_STATE", COURSE / ".lab"), "cache")
        if not (state / "cache").is_symlink():
            cache.mkdir(parents=True, exist_ok=True)
            (state / "cache").symlink_to(cache.resolve())
        self.env = os.environ | {
            "LPIC1_LABS": str(Path(job.course, "labs")),
            "LPIC1_PREFIX": self.name,
            "LPIC1_STATE": str(state),
            "LPIC1_TIMEOUT": str(seconds),
            "LPIC1_COMMAND": "./lab",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        if not internet:
            self.env["LPIC1_OFFLINE"] = "1"
        # An agent's program may start us without these two, and Podman needs them.
        runtime = Path("/run/user", str(os.getuid()))
        if runtime.is_dir():
            self.env.setdefault("XDG_RUNTIME_DIR", str(runtime))
            self.env.setdefault("DBUS_SESSION_BUS_ADDRESS", f"unix:path={runtime}/bus")

    def lab(self, *arguments, stdin="") -> tuple[int, str]:
        return execute([COURSE / "lab", *arguments], stdin=stdin, env=self.env, timeout=LAB_SECONDS)

    def start(self, lab) -> tuple[int, str]:
        self.close()
        return self.lab("start", lab)

    def run(self, script, user="student", machine="debian") -> tuple[int, str]:
        return self.lab("run", machine, user, stdin=script)

    def check(self, lab) -> tuple[int, str]:
        return self.lab("check", lab)

    def close(self) -> None:
        """Removes every container, network and VM disk of this job, also those of its self-tests."""
        sweep(self.name, self.env)
        for disks in Path(self.job.folder, "lab").glob("*-vm"):
            shutil.rmtree(disks, ignore_errors=True)

    def machine_of(self, lab) -> str:
        found = re.match(r"---\nmachines: (\w+)", Path(self.job.course, "labs", lab, "task.md").read_text())
        return found[1] if found else "debian"

    def replay(self, finding) -> tuple[bool, bool, str]:
        """In fresh machines, does what a finding says. Did its script end well, and did the check pass?"""
        lab = finding["lab"]
        try:
            status, said = self.start(lab)
            if status:
                return False, False, f"the lab did not start:\n{said}"
            ended, output = self.run(finding["script"], machine=self.machine_of(lab))
            passed, verdict = self.check(lab)
            return ended == 0, passed == 0, f"{output[-2000:]}\n{verdict}".strip()
        finally:
            self.close()


def sweep(name, env=None) -> None:
    """Removes every container and network whose name begins like this."""
    mine = f"name=^{re.escape(name)}"
    for find, remove in (
        (["ps", "-aq", "--filter", mine], ["rm", "-f", "-t", "2"]),
        (["network", "ls", "-q", "--filter", mine], ["network", "rm"]),
    ):
        status, found = execute(["podman", *find], env=env, timeout=60)
        if status == 0 and found.split():
            execute(["podman", *remove, *found.split()], env=env, timeout=120)


# --- gates --------------------------------------------------------------------------------------


def changes(job, since="HEAD") -> list[str]:
    """The files that differ from a commit, with the new ones, and those that git ignores."""
    listed = git(job.tree, "diff", "--name-only", "--no-renames", "-z", since)
    listed += git(job.tree, "ls-files", "--others", "-z")
    return sorted({name for name in listed.split("\0") if name})


def changed_labs(job) -> list[str]:
    names = {path.split("/")[2] for path in changes(job, job.base) if path.count("/") > 2 and path.startswith("lpic-1/labs/")}
    return sorted(name for name in names if Path(job.course, "labs", name).is_dir())


def scope(job, bench) -> tuple[bool, str]:
    """Only the files of this job, and only plain ones. The next gates run programs from this copy."""
    topic = job.objective.split(".")[0]
    exam = "101" if int(topic) <= 104 else "102"
    allowed = [pattern.format(objective=job.objective, topic=topic, exam=exam) for pattern in ALLOWED[job.kind]]
    problems = []
    changed = changes(job)
    for name in changed:
        path = job.tree / name
        if not any(fnmatch.fnmatchcase(name, pattern) for pattern in allowed):
            problems.append(f"{name} is not a file that this job may change. Put it back as it was.")
        elif path.is_symlink() or (path.exists() and not path.is_file()):
            problems.append(f"{name} is not a plain file")
    before = git(job.tree, "ls-tree", "-d", "--name-only", f"{job.base}:lpic-1/labs").split()
    now = all_labs(job.course)
    if job.kind == "improve" and set(before) != set(now):
        problems.append("this job improves what is there: it may not add, rename or remove a lab")
    if job.kind == "expand":
        touched = changed_labs(job)
        problems += [f"{lab} was there before: this job may only add a lab" for lab in touched if lab in before]
        problems += [f"{lab} is gone: this job may only add a lab" for lab in before if lab not in now]
        if len(set(touched) - set(before)) != 1:
            problems.append(f"this job has to add one lab, in labs/{job.objective}-<name>/")
    return not problems, "\n".join(problems) or "changes only " + ", ".join(changes(job, job.base) or ["nothing"])


def static(job, bench) -> tuple[bool, str]:
    status, output = execute([Path(job.course, "tools", "check")], env=bench.env, timeout=LAB_SECONDS)
    return status == 0, output.strip()


def selftest(job, bench) -> tuple[bool, str]:
    labs = changed_labs(job)
    if not labs:
        return True, "no lab changed"
    status, output = bench.lab("selftest", *labs)
    return status == 0, output.strip()


def fixed(job, bench) -> tuple[bool, str]:
    """What proved a finding has to end differently now, unless the agent refused the finding with a reason."""
    refused = {entry.get("id") for entry in job.answer.get("not_fixed", [])}
    lines, good = [], True
    for finding in job.findings:
        if not finding.get("reproduced") or finding["id"] in refused:
            continue
        _, passed, said = bench.replay(finding)
        right = passed if finding["kind"] == "too-strict" else not passed
        now = "passes" if passed else "fails"
        lines.append(f"{'ok' if right else 'FAILED'}  finding {finding['id']} ({finding['kind']}): the check {now} after its script")
        if not right:
            good = False
            lines.append(said)
    return good, "\n".join(lines) or "no reproduced finding to replay"


GATES = (("scope", scope), ("static checks", static), ("self-test", selftest), ("findings", fixed))


def run_gates(job, bench) -> list[dict]:
    """Stops at the first gate that fails, as each one relies on those before it."""
    results = []
    for name, gate in GATES:
        good, detail = gate(job, bench)
        results.append({"name": name, "ok": good, "detail": detail})
        if not good:
            break
    return results
