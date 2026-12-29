"""The checks behind tools/check: does the material cover the exam, and do its parts fit together?"""

import collections
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "quiz"))
import quiz  # noqa: E402

problems = []
objectives = quiz.load_objectives()

# Questions: three times the weight or more, so that a third mock exam is not an earlier one again. Each one complete.
for exam in ("101", "102"):
    questions = quiz.load_questions(exam)
    count = collections.Counter(question["objective"] for question in questions)
    for number, objective in objectives.items():
        if quiz.matches(number, exam) and count[number] < 3 * objective["weight"]:
            problems.append(f"quiz: {number} has {count[number]} questions, and needs {3 * objective['weight']}, three times its weight")
    for question in questions:
        name = f"quiz: {question['objective']} '{question['ask'][:50]}'"
        if set(question) - {"objective"} not in ({"ask", "fill", "why"}, {"ask", "right", "wrong", "why"}):
            problems.append(f"{name}: needs ask, why, and either fill or right and wrong")
            continue
        options = question.get("right", []) + question.get("wrong", [])
        if len(set(options)) != len(options):
            problems.append(f"{name}: has the same option twice")
        words = {2: "TWO", 3: "THREE"}
        if len(question.get("right", [])) > 1 and words[len(question["right"])] not in question["ask"]:
            problems.append(f"{name}: does not say how many answers to choose")

# Labs: four files, a known objective in the name, known machines.
for lab in sorted((ROOT / "labs").iterdir()):
    if not lab.is_dir():
        continue
    if {file.name for file in lab.iterdir()} != {"task.md", "setup.sh", "check.sh", "solution.sh"}:
        problems.append(f"{lab.name}: needs task.md, setup.sh, check.sh and solution.sh, and nothing else")
        continue
    number = lab.name.split("-")[0]
    task = (lab / "task.md").read_text()
    if number not in objectives or f"\nObjective {number}\n" not in task:
        problems.append(f"{lab.name}: the name and the line 'Objective ...' must have the same known number")
    machines = re.match(r"---\nmachines: (.+)\n(?:internet: yes\n)?---\n# ", task)
    if not machines or not set(machines[1].split()) <= {"debian", "rocky", "suse", "vm"}:
        problems.append(f"{lab.name}: task.md must begin with its machines, and then the title")
    if not (lab / "check.sh").read_text().endswith("\nfinish\n"):
        problems.append(f"{lab.name}: check.sh must end with finish")

# Notes: a section for each objective, which mentions every term that LPI lists for it.
sections = {}
for file in sorted((ROOT / "notes").glob("*.md")):
    for part in re.split(r"^## ", file.read_text(), flags=re.M)[1:]:
        sections[part.split()[0]] = part.lower()
for number, objective in objectives.items():
    if number not in sections:
        problems.append(f"notes: no section '## {number}'")
        continue
    for term in objective["terms"]:
        if not re.search(r"(?<![\w-])" + re.escape(term.lower()) + r"(?![\w])" if term[-1].isalnum() else re.escape(term.lower()), sections[number]):
            problems.append(f"notes: {number} does not mention {term}")

# Companions: every topic leads to its quest, its business guide and its satire, and the README lists the same three.
readme = (ROOT / "README.md").read_text()
for file in sorted((ROOT / "notes").glob("*.md")):
    row = next((line for line in readme.splitlines() if line.startswith(f"| [{file.name[:3]}](notes/{file.name})")), "")
    for site in ("https://it-journey.dev/", "https://www.bash-365.com/", "https://lifehacker.dev/"):
        link = re.search(r"\]\((" + re.escape(site) + r"[^)]+)\)", file.read_text())
        if not link or link[1] not in row:
            problems.append(f"notes/{file.name}: needs a link to {site}, and the same one in the README's table")

# Links between the files of this repository.
for file in [*ROOT.glob("*.md"), *ROOT.glob("notes/*.md"), *ROOT.glob("labs/*/*.md")]:
    for target in re.findall(r"\]\((?!https?:)([^)#]+)", file.read_text()):
        if not (file.parent / target).exists():
            problems.append(f"{file.relative_to(ROOT)}: the link to {target} leads nowhere")

print("\n".join(problems))
sys.exit(1 if problems else 0)
