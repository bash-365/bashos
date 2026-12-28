"""Asks the questions in this directory. `./lab quiz` and `./lab exam` run it.

It needs only the standard library of Python 3.11 or later.
"""

import argparse
import datetime
import os
import pathlib
import random
import sys
import textwrap
import time
import tomllib

ROOT = pathlib.Path(__file__).resolve().parent.parent
STATE = pathlib.Path(os.environ.get("LPIC1_STATE", ROOT / ".lab"))
EXAM_MINUTES = 90


class Stop(Exception):
    """The person has had enough."""


def load_objectives():
    """{"103.7": {"title": ..., "weight": ..., "terms": [...]}, ...}"""
    with open(ROOT / "objectives.toml", "rb") as file:
        topics = tomllib.load(file)
    return {
        f"{topic}.{number}": objective
        for topic, content in topics.items()
        for number, objective in content.items()
        if isinstance(objective, dict)
    }


def load_questions(exam):
    with open(ROOT / "quiz" / f"exam-{exam}.toml", "rb") as file:
        content = tomllib.load(file)
    return [dict(question, objective=number) for number, group in content.items() for question in group]


def show(text, indent=""):
    """Wraps prose, and leaves indented lines (code) as they are."""
    for line in text.splitlines():
        print(indent + line if line.startswith("    ") else textwrap.fill(line, 96, initial_indent=indent, subsequent_indent=indent))


def read(prompt):
    try:
        reply = input(prompt).strip()
    except (EOFError, KeyboardInterrupt):
        print()
        raise Stop from None
    if reply.lower() in ("quit", "exit"):
        raise Stop
    return reply


def normal(text):
    return " ".join(text.split())


def ask(question):
    """Puts the question, and returns whether the reply was right."""
    show(question["ask"])
    print()
    if "fill" in question:
        reply = ""
        while not reply:
            reply = read("Your answer: ")
        return normal(reply) in question["fill"]

    options = question["right"] + question["wrong"]
    random.shuffle(options)
    letters = "ABCDEFGH"[: len(options)]
    for letter, option in zip(letters, options, strict=True):
        print(f"  {letter}  {option}")
    print()
    count = len(question["right"])
    prompt = "Your choice: " if count == 1 else f"Your {count} choices, such as AC: "
    while True:
        chosen = {letter for letter in read(prompt).upper() if letter.isalnum()}
        if len(chosen) == count and chosen <= set(letters):
            return {options[letters.index(letter)] for letter in chosen} == set(question["right"])
        print(f"Please type {count} of the letters {letters[0]} to {letters[-1]}, or quit.")


def explain(question):
    show("Right answer: " + (question["fill"][0] if "fill" in question else "; ".join(question["right"])))
    show(question["why"])


def quiz(what, number):
    questions = [q for exam in ("101", "102") for q in load_questions(exam) if matches(q["objective"], what)]
    if not questions:
        sys.exit(f"No questions about '{what}'. Try an exam (101), a topic (103) or an objective (103.7).")
    random.shuffle(questions)
    questions = questions[:number]
    objectives = load_objectives()
    asked = right = 0
    print("Type quit to stop.")
    try:
        for question in questions:
            print(f"\n[{asked + 1} of {len(questions)}] {question['objective']} {objectives[question['objective']]['title']}\n")
            good = ask(question)
            asked += 1
            right += good
            print("\nRight." if good else "\nNot right.")
            explain(question)
    except Stop:
        pass
    if asked:
        print(f"\n{right} of {asked} right.")


def matches(objective, what):
    """101 is both an exam and its first topic. As the exam is what you register for, it wins."""
    if what is None:
        return True
    topic = int(objective.split(".")[0])
    if what == "101":
        return topic <= 104
    if what == "102":
        return topic >= 105
    return objective == what or str(topic) == what


def paper(which):
    """The questions of a mock exam: from each objective as many as its weight, which makes 60."""
    questions = load_questions(which)
    chosen = []
    for number, objective in load_objectives().items():
        there = [question for question in questions if question["objective"] == number]
        chosen += random.sample(there, min(objective["weight"], len(there)))
    random.shuffle(chosen)
    return chosen


def exam(which):
    questions = paper(which)
    end = time.monotonic() + EXAM_MINUTES * 60
    print(f"Mock exam {which}: {len(questions)} questions in {EXAM_MINUTES} minutes. The answers come at the end.")
    print("Type quit to stop early; questions you have not answered count as wrong.")
    results = []
    try:
        for index, question in enumerate(questions, 1):
            left = int(end - time.monotonic()) // 60
            print(f"\n[{index} of {len(questions)}, {left} minutes left]\n")
            good = ask(question)
            if time.monotonic() > end:
                print("\nThe time is up, so this answer does not count.")
                break
            results.append((question, good))
    except Stop:
        pass
    if results:
        report(which, questions, results)


def report(which, questions, results):
    objectives = load_objectives()
    missed = [question for question, good in results if not good]
    if missed:
        print("\n==== What went wrong ====")
    for question in missed:
        print(f"\n{question['objective']} {objectives[question['objective']]['title']}\n")
        show(question["ask"])
        explain(question)

    print("\n==== Result ====\n")
    for topic in sorted({question["objective"].split(".")[0] for question in questions}):
        total = sum(question["objective"].startswith(topic) for question in questions)
        right = sum(good for question, good in results if question["objective"].startswith(topic))
        print(f"  Topic {topic}  {right:2} of {total}")
    right = sum(good for _, good in results)
    percent = round(100 * right / len(questions))
    print(f"\n{right} of {len(questions)} right, {percent} %.")
    show("LPI reports a score from 200 to 800, and 500 passes. How many right answers that takes depends on the questions, so this percentage is not an LPI score.")
    STATE.mkdir(parents=True, exist_ok=True)
    with open(STATE / "exams", "a") as file:
        file.write(f"{datetime.date.today()} exam {which}: {right} of {len(questions)}\n")


def main():
    parser = argparse.ArgumentParser(prog=os.environ.get("LPIC1_COMMAND", "./lab"))
    commands = parser.add_subparsers(dest="command", required=True)
    quiz_parser = commands.add_parser("quiz")
    quiz_parser.add_argument("what", nargs="?", help="an exam (101), a topic (103) or an objective (103.7)")
    quiz_parser.add_argument("-n", type=int, default=None, help="how many questions")
    exam_parser = commands.add_parser("exam")
    exam_parser.add_argument("which", choices=["101", "102"])
    arguments = parser.parse_args()
    if arguments.command == "quiz":
        quiz(arguments.what, arguments.n)
    else:
        exam(arguments.which)


if __name__ == "__main__":
    main()
