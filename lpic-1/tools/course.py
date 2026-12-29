#!/usr/bin/env python3
"""Writes the whole course as one file for its site: python3 tools/course.py > course.json

The format is study/course/v1 (https://github.com/bash-365/study/blob/main/docs/course-format.md).
The notes, questions and labs stay the only place where the course is written; this reads them.
It needs only the standard library of Python 3.11 or later.
"""

import datetime
import hashlib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "quiz"))
import quiz  # noqa: E402

REPOSITORY = "https://github.com/bash-365/bashos"
SOURCE = f"{REPOSITORY}/tree/main/lpic-1"
EXAMS = {"101": range(101, 105), "102": range(105, 111)}
CODE = re.compile(r"(`+)(?:(?!\1).)+?\1", re.S)
LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)\)")

START = """
1. **Read a lesson** of the [[topic:103|guide]], and try its commands in a terminal.
2. **Do its lab.** The labs run in practice machines on your own computer, so nothing you do there can harm it. A check tells you what is right and what is missing.
3. **Practise its questions.** What you miss comes back in the review, first after a day, then later and later.
4. **Take a mock exam** when you have read the topics of one exam. You need both exams for the certification, in any order.

**Start here:** read [[lesson:101.1|Topic 101]], then set up the labs. The [labs](https://bash-365.github.io/bashos/lpic-1/labs/) are listed on this site.

For the labs you need Linux with [Podman](https://podman.io), Bash and Python 3.11 or later, and no root rights. On a Mac, install Podman, run `podman machine init` and `podman machine start`, and use a Linux VM if `/dev/kvm` is missing. On Windows, use WSL2 with Podman inside the Linux distribution. Native Windows is not supported.

```bash
git clone https://github.com/bash-365/bashos.git
cd bashos/lpic-1
./lab start 103.7     # set up a lab, and show its task
./lab shell           # work on it in a real Linux machine
./lab check           # find out what is right, and what is missing
```

`./lab quiz` and `./lab exam` ask the questions of this site in the terminal.
"""

ABOUT_EXAM = """
The real exam {code} has 60 questions in 90 minutes. Most are multiple choice, and for some you type a command, an option or a path. The questions here are written for this course, and none is from the real exam. On the real exam, an objective's weight is its relative importance: a heavier objective usually brings more questions, but the count is not a promise. This mock exam does give each objective as many questions as its weight.

LPI reports a score from 200 to 800, and 500 passes. How many right answers that takes depends on the questions, so your share here is not an LPI score.
"""

NOTICE = f"""
An independent course, neither made nor endorsed by the Linux Professional Institute. LPI and LPIC are its trademarks. Before you register, check [LPI's page about LPIC-1](https://www.lpi.org/our-certifications/lpic-1-overview/). The course is [open source]({SOURCE}) under the MIT licence.
"""

MACHINES = {
    "debian": "a container with Debian 13",
    "rocky": "a container with Rocky Linux 10",
    "suse": "a container with openSUSE Leap 16",
    "vm": "a virtual machine with Debian 13",
}


def outside_code(text, change):
    """Applies `change` to what is not code: `spans`, and lines with an indent of four."""
    done = []
    for line in text.strip("\n").split("\n"):
        if line.startswith("    "):
            done.append(line)
            continue
        parts, end = [], 0
        for match in CODE.finditer(line):
            parts += [change(line[end : match.start()]), match[0]]
            end = match.end()
        done.append("".join(parts) + change(line[end:]))
    return "\n".join(done)


def escaped(text):
    """The terminal shows `*` and `_` as they are, so on a page they must not become markup."""
    return outside_code(text, lambda part: re.sub(r"([\\*_\[\]<~])", r"\\\1", part))


def is_code(options):
    """Whether these options are commands and names, or sentences: a sentence begins with a capital."""
    return all(re.match(r"[^A-Z\s`]|[A-Z_]+=", option) and "`" not in option for option in options)


def fenced(text):
    ticks = "`" * (max(map(len, re.findall("`+", text)), default=0) + 1)
    space = " " if text[0] == "`" or text[-1] == "`" else ""
    return f"{ticks}{space}{text}{space}{ticks}"


def questions(exam):
    for question in quiz.load_questions(exam):
        # The id is made from the question, so that it stays when others are added around it.
        name = f"{question['objective']}-{hashlib.sha256(question['ask'].encode()).hexdigest()[:6]}"
        out = {"id": name, "objective": question["objective"], "ask": escaped(question["ask"]), "why": escaped(question["why"])}
        if "fill" in question:
            out["accept"] = question["fill"]
        else:
            show = fenced if is_code(question["right"] + question["wrong"]) else escaped
            out["options"] = [{"text": show(text), "right": True} for text in question["right"]]
            out["options"] += [{"text": show(text)} for text in question["wrong"]]
        yield out


def linked(text, place):
    """Links between files of the course become links between its pages, and others lead to GitHub."""

    def target(match):
        label, path = match[1], match[2]
        if re.match(r"https?:|mailto:", path):
            return match[0]
        path, _, anchor = path.partition("#")
        file = (place / path).resolve() if path else place
        if not file.exists():
            sys.exit(f"{place}: the link to {path} leads nowhere")
        inside = file.relative_to(ROOT).as_posix() if file.is_relative_to(ROOT) else ""
        if match_lab := re.match(r"labs/([^/]+)(?:/task\.md)?$", inside):
            return f"[[lab:{match_lab[1]}|{label}]]"
        if match_note := re.match(r"notes/(\d+)-", inside):
            section = re.match(r"(\d{3})(\d)-", anchor)
            return f"[[lesson:{section[1]}.{section[2]}|{label}]]" if section else f"[[topic:{match_note[1]}|{label}]]"
        return f"[{label}]({REPOSITORY}/blob/main/{file.relative_to(ROOT.parent).as_posix()}{'#' + anchor if anchor else ''})"

    fence = False
    lines = []
    for line in text.split("\n"):
        if line.startswith("```"):
            fence = not fence
        lines.append(line if fence else outside_code(line, lambda part: LINK.sub(target, part)) if line else line)
    return "\n".join(lines)


def topic(file, objectives):
    """A topic and its lessons, from one file of notes."""
    head, *sections = re.split(r"^## ", file.read_text(), flags=re.M)
    number, title = re.search(r"^# Topic (\d+): (.+)$", head, re.M).groups()
    summary = re.search(r"^> (.+)$", head, re.M)[1]
    about = re.sub(r"^(#|>) .*\n?", "", head, flags=re.M).strip()
    out = {"id": number, "code": number, "title": title, "summary": summary}
    # The same topic on the other sites is a line of links in the notes, kept at the bottom.
    if elsewhere := re.search(r"^This topic elsewhere: (.+)$", file.read_text(), re.M):
        out["links"] = []
        for part in re.finditer(r"(?:the |and the )?([a-z ]+) \[([^\]]+)\]\((https:[^)]+)\)", elsewhere[1]):
            out["links"].append({"title": part[2], "url": part[3], "note": part[1].removeprefix("and ").removeprefix("the ")})
        about = about.replace(elsewhere[0], "").strip()
    if about:
        out["about"] = linked(about, file.parent)
    lessons = []
    for section in sections:
        name, _, body = section.partition("\n")
        code, title = name.split(" ", 1)
        if title != objectives[code]["title"]:
            sys.exit(f"{file.name}: {code} is called '{title}', and in objectives.toml '{objectives[code]['title']}'")
        body = re.sub(r"\A\s*Weight \d+[^\n]*\n", "", body).strip()
        body = re.sub(r"\n*<div data-search-exclude markdown=\"1\">\s*This topic elsewhere: .+?\s*</div>\s*", "\n", body, flags=re.S)
        body = re.sub(r"^This topic elsewhere: .+$", "", body, flags=re.M).strip()
        lessons.append({"id": code, "code": code, "topic": number, "title": title, "objectives": [code], "body": linked(body, file.parent)})
    return out, lessons


def lab(directory):
    text = (directory / "task.md").read_text()
    machines = re.match(r"---\nmachines: (.+)\n", text)[1].split()
    title = re.search(r"^# (.+)$", text, re.M)[1]
    number = re.search(r"^Objective (\S+)$", text, re.M)[1]
    task = text.split(f"\nObjective {number}\n", 1)[1].strip()
    hint = re.search(r"^Useful: (.+)\Z", task, re.M | re.S)
    if hint:
        task = task[: hint.start()].strip()
    single = len(list(directory.parent.glob(f"{number}-*"))) == 1
    name = number if single else directory.name
    solution = re.sub(r"\A#!.*\n", "", (directory / "solution.sh").read_text()).strip()
    out = {
        "id": directory.name, "title": title.replace("`", ""), "objective": number, "task": linked(task, directory),
        "commands": [
            {"title": "Set it up", "run": f"./lab start {name}"},
            {"title": "Work on it, in a shell of the practice machine", "run": "./lab shell"},
            {"title": "Check your work, as often as you like", "run": "./lab check"},
        ],
        "needs": f"Linux with Podman, and the course's repository: the home page has the commands. This lab uses {' and '.join(MACHINES[m] for m in machines)}.",
        "solution": f"```bash\n{solution}\n```",
    }
    if hint:
        out["hint"] = linked("Useful: " + hint[1].strip(), directory)
    return out


def course():
    objectives = quiz.load_objectives()
    topics, lessons = [], []
    for file in sorted((ROOT / "notes").glob("*.md")):
        one, its = topic(file, objectives)
        topics.append(one)
        lessons += its
    by_exam = {exam: [n for n in objectives if int(n.split(".")[0]) in numbers] for exam, numbers in EXAMS.items()}
    heavy = sorted(objectives, key=lambda n: -objectives[n]["weight"])
    readme = (ROOT / "README.md").read_text()
    checked = re.search(r"last compared with both on (\d+ \w+ \d{4})", readme)[1]
    machine = re.search(r"^## (Working in a machine\n.+?)(?=^## )", readme, re.M | re.S)[1]
    return {
        "schema": "study/course/v1",
        "id": "lpic-1",
        "title": "LPIC-1",
        "summary": "Everything to prepare for the LPIC-1 certification as a Linux administrator: a lesson for every objective, labs in real machines, questions with explanations, and mock exams.",
        "edition": "LPIC-1 version 5.0: exams 101-500 and 102-500",
        "checked": datetime.datetime.strptime(checked, "%d %B %Y").date().isoformat(),
        "skin": "air",
        "notice": NOTICE.strip(),
        "start": f"{START.strip()}\n\n### {machine.strip()}",
        "source": SOURCE,
        "feedback": f"{REPOSITORY}/issues/new",
        "links": [
            {"title": "LPI: LPIC-1", "url": "https://www.lpi.org/our-certifications/lpic-1-overview/", "note": "the certification, its price, and where to take it"},
            {"title": "LPI: the objectives of version 5.0", "url": "https://wiki.lpi.org/wiki/LPIC-1_Objectives_V5.0", "note": "the official list that this course follows"},
            {"title": "bashOS", "url": "https://bash-365.github.io/bashos/", "note": "the project that this course belongs to"},
        ],
        "topics": topics,
        "objectives": [
            {"id": number, "code": number, "topic": number.split(".")[0], "title": objective["title"], "weight": objective["weight"], "terms": objective["terms"]}
            for number, objective in objectives.items()
        ],
        "lessons": lessons,
        "questions": [question for exam in EXAMS for question in questions(exam)],
        "tracks": [
            {"id": "exam-101", "title": "Exam 101", "summary": "The system: hardware, boot, packages, the command line, filesystems.", "lessons": by_exam["101"]},
            {"id": "exam-102", "title": "Exam 102", "summary": "The administrator's work: scripts, users, services, the network, security.", "lessons": by_exam["102"]},
            {"id": "weights", "title": "Little time", "summary": "The objectives with the most questions, from both exams.", "lessons": [n for n in heavy if objectives[n]["weight"] >= 4]},
        ],
        "exams": [
            {
                "id": exam, "code": exam, "title": f"Exam {exam}", "about": ABOUT_EXAM.format(code=f"{exam}-500").strip(),
                "sections": [{"title": f"Exam {exam}", "minutes": quiz.EXAM_MINUTES, "pick": [{"objective": n, "count": objectives[n]["weight"]} for n in by_exam[exam]]}],
            }
            for exam in EXAMS
        ],
        "labs": [lab(directory) for directory in sorted((ROOT / "labs").iterdir(), key=lambda d: [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", d.name)]) if directory.is_dir()],
    }


if __name__ == "__main__":
    json.dump(course(), sys.stdout, ensure_ascii=False, indent=1)
    print()
