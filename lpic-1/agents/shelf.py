"""What the pupil keeps and what it reads: a database with every try, a search over the notes, and the notes as skills."""

from __future__ import annotations

import datetime
import json
import re
import sqlite3
import threading
import tomllib
from pathlib import Path

TABLES = """
create table if not exists runs (
  id text primary key, kind text, begun text, ended text, model text, digest text, settings text, harness text
);
create table if not exists steps (
  run text, item text, number integer, messages text, reply text, script text, output text, verdict text,
  passed integer, done integer, points integer, calls integer, tokens_in integer, tokens_out integer, seconds real, primary key (run, item, number)
);
create table if not exists exercises (run text, number integer, found text, primary key (run, number));
"""
STEP = ("number", "messages", "script", "output", "verdict", "passed", "done", "points", "calls", "tokens_in", "tokens_out", "seconds")
PAGES = 1  # how many sections of the notes go into a prompt: a second one gained nothing
# Words of nearly every task, which say nothing about its subject.
COMMON = set("a all an and are as at be by do does for from has have in into is it its no not of on only or that the their them "
             "there these this to use useful user was what which with without file files make so".split())


class UnknownRun(LookupError):
    """The database has no run of this name."""


class Records:
    """Runs and their steps, in one SQLite file. Threads may share it."""

    def __init__(self, file):
        Path(file).parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()
        self.db = sqlite3.connect(file, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(TABLES)

    def write(self, order, values=()) -> None:
        with self.lock, self.db:
            self.db.execute(order, values)

    def read(self, order, values=()) -> list[dict]:
        with self.lock:
            return [dict(row) for row in self.db.execute(order, values)]

    def begin(self, run, kind, model, settings, harness) -> None:
        self.write("insert into runs values (?, ?, ?, null, ?, ?, ?, ?)",
                   (run, kind, now(), model.name, model.digest, json.dumps(settings), harness))

    def end(self, run) -> None:
        self.write("update runs set ended = ? where id = ?", (now(), run))

    def add(self, run, item, step) -> None:
        row = {"run": run, "item": item, "reply": step["text"], "calls": 1} | {key: value for key, value in step.items() if key in STEP}
        self.write(f"insert into steps ({', '.join(row)}) values ({', '.join('?' * len(row))})", tuple(row.values()))

    def keep(self, run, number, found) -> None:
        self.write("insert into exercises values (?, ?, ?)", (run, number, json.dumps(found)))

    def kept(self, run) -> list[dict]:
        rows = self.read("select number, found from exercises where run = ? order by number", (run,))
        return [{"number": row["number"]} | json.loads(row["found"]) for row in rows]

    def runs(self, kinds) -> list[str]:
        marks = ", ".join("?" * len(kinds))
        return [row["id"] for row in self.read(f"select id from runs where ended is not null and kind in ({marks}) order by begun", kinds)]

    def steps(self, run, item="") -> list[dict]:
        return self.read("select * from steps where run = ? and (? = '' or item = ?) order by item, number", (run, item, item))

    def last_tries(self, run) -> list[dict]:
        return self.read("select *, max(number) from steps where run = ? and number > 0 group by item order by item", (run,))

    def result(self, run) -> dict:
        """A run with one entry for each lab or question."""
        found = self.read("select * from runs where id = ?", (run,))
        if not found:
            raise UnknownRun(run)
        head, items = found[0], {}
        for step in self.steps(run):
            item = items.setdefault(step["item"], {"id": step["item"], "passed": False, "tries": 0, "calls": 0, "tokens_in": 0,
                                                   "tokens_out": 0, "seconds": 0.0, "done": 0, "points": 0, "detail": ""})
            item["calls"] += step["calls"]
            for key in ("tokens_in", "tokens_out", "seconds"):
                item[key] = round(item[key] + step[key], 1)
            if step["number"]:
                item |= {"passed": bool(step["passed"]), "tries": step["number"], "done": step["done"], "points": step["points"]}
                missing = re.findall(r"^ *missing +(.+)$", step["verdict"], flags=re.M)
                item["detail"] = "" if step["passed"] else "missing: " + "; ".join(missing) if missing else step["output"][-300:].strip()
        return {
            "run": run, "kind": head["kind"], "model": head["model"], "digest": head["digest"], "harness": head["harness"],
            "settings": json.loads(head["settings"]), "items": list(items.values()),
            "seconds": seconds(head["begun"], head["ended"]) if head["ended"] else 0,
        }

    def close(self) -> None:
        self.db.close()


def now() -> str:
    return datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds")


def seconds(begin, end) -> float:
    return (datetime.datetime.fromisoformat(end) - datetime.datetime.fromisoformat(begin)).total_seconds()


class Shelf:
    """The notes, cut into sections. It finds the one about a task by its words (BM25)."""

    def __init__(self, course):
        self.db = sqlite3.connect(":memory:", check_same_thread=False)
        self.lock = threading.Lock()
        self.db.execute("create virtual table pages using fts5 (objective unindexed, title, body, tokenize = 'porter unicode61')")
        self.db.executemany("insert into pages values (?, ?, ?)", notes(course))
        self.basics = basics(course)

    def find(self, text) -> list[tuple[str, str]]:
        """The objectives and texts of the best sections."""
        words = {word for word in re.findall(r"[a-z0-9]{2,}", text.lower()) if word not in COMMON}
        if not words:
            return []
        query = " OR ".join(f'"{word}"' for word in sorted(words))
        order = "select objective, body from pages where pages match ? order by bm25(pages, 0, 4, 1) limit ?"
        with self.lock:
            return self.db.execute(order, (query, PAGES)).fetchall()

    def pages(self, text) -> str:
        """What goes into the prompt."""
        return "\n\n".join(["These pages may help:", self.basics, *(body for _, body in self.find(text))])


def basics(course) -> str:
    """What the README says about every lab. A person reads it once, and a model has to be told each time."""
    found = re.search(r"^## Working in a machine\n.*?(?=^## |\Z)", Path(course, "README.md").read_text(), flags=re.M | re.S)
    return found[0].strip() if found else ""


def notes(course):
    """One page for each objective: a `## 103.7 ...` section."""
    for file in sorted(Path(course, "notes").glob("*.md")):
        for section in re.split(r"^(?=## )", file.read_text(), flags=re.M)[1:]:
            title, body = section.split("\n", 1)
            yield title.split()[1], title[3:], f"{title}\n{body.strip()}"


def write_skills(course, place) -> list[Path]:
    """The notes as skills for coding agents, one for each topic: they load the section that they need.

    They are made from the notes and never edited, so that people and models learn from one text.
    """
    listed = tomllib.loads(Path(course, "objectives.toml").read_text())
    pages, written = {objective: (title, body) for objective, title, body in notes(course)}, []
    for topic, objectives in listed.items():
        mine = {f"{topic}.{key}": value for key, value in objectives.items() if isinstance(value, dict)}
        words = re.sub(r"[^a-z0-9]+", "-", objectives["title"].lower()).strip("-")
        name = f"linux-{words.removeprefix('linux-')}"[:64].strip("-")
        folder = Path(place, name)
        (folder / "references").mkdir(parents=True, exist_ok=True)
        about = f"{objectives['title']} on Linux, as in LPIC-1 topic {topic}: " + "; ".join(value["title"].lower() for value in mine.values())
        lines = [f"- [{pages[number][0]}](references/{number}.md): {', '.join(value['terms'])}" for number, value in mine.items()]
        text = f"---\nname: {name}\ndescription: {json.dumps(about + '. Use it for a task or question about these.')}\n---\n\n"
        text += f"# {objectives['title']}\n\nRead the page that fits the task before you act:\n\n" + "\n".join(lines) + "\n"
        (folder / "SKILL.md").write_text(text)
        for number in mine:
            # Links lead to files of the course, which a skill does not have.
            page = re.sub(r"^Weight .*\n+", "\n", pages[number][1], flags=re.M)
            (folder / "references" / f"{number}.md").write_text(re.sub(r"^## ", "# ", page, count=1) + "\n")
        written.append(folder)
    return written
