#!/usr/bin/env python3
"""Build the public site: the repository's own documents, staged and rendered by MkDocs.

    python3 site/build.py            # into site/_out; a broken link or anchor fails the build
    python3 site/build.py --serve    # preview on http://127.0.0.1:8001/bashos/

Documents keep their one home in the repository. This script copies the ones in PAGES into
site/_src, points their links at each other or at GitHub, and derives the command and lab lists
from their sources. It is a script and not a MkDocs hook, so that a successor of MkDocs that reads
mkdocs.yml can take over (docs/adr/0008-public-site.md).

Needs site/requirements.txt.
"""

from __future__ import annotations

import argparse
import posixpath
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
SRC = SITE / "_src"
OUT = SITE / "_out"
GITHUB = "https://github.com/bash-365/bashos"
URL = "https://bash-365.github.io/bashos/"
IMAGES = {".png", ".gif", ".svg", ".jpg", ".webp"}

# Page on the site -> document in the repository. mkdocs.yml has the navigation.
PAGES = {
    "desktop-tour.md": "docs/DESKTOP-TOUR.md",
    "desktop.md": "docs/DESKTOP.md",
    "opencode.md": "docs/OPENCODE.md",
    "harness.md": "docs/HARNESS.md",
    "services.md": "docs/SERVICES.md",
    "os.md": "docs/OS.md",
    "amrchy.md": "docs/AMRCHY.md",
    "one-os.md": "docs/ONE-OS.md",
    "boot.md": "docs/BOOT.md",
    "chui.md": "chui/README.md",
    "lpic-1/index.md": "lpic-1/README.md",
    **{
        f"lpic-1/{note.name}": f"lpic-1/notes/{note.name}"
        for note in sorted((ROOT / "lpic-1" / "notes").glob("*.md"))
    },
    "contributing.md": "CONTRIBUTING.md",
    "security.md": "SECURITY.md",
}
# Sections that stay in the repository: the plan for the maintainer's own machine is no guide.
LEFT_OUT = {"docs/OS.md": ["The X870E, step by step"]}

FENCE = re.compile(r"^\s*(```|~~~)")
LIST = re.compile(r"^(?P<indent> *)(?P<marker>[-*+]|\d+[.)]) +")
LINK = re.compile(r"(?P<open>\]\()(?P<target>[^)\s]+)(?P<close>(?:\s+\"[^\"]*\")?\))")
HTML_IMAGE = re.compile(r'^<img src="([^"]+)" alt="([^"]+)" width="(\d+)">$')
CODE = re.compile(r"(`+)(?:(?!\1).)+\1")


class Problem(Exception):
    """A document that the site cannot show as it is."""


# --- documents --------------------------------------------------------------------------------


def split_front_matter(text: str) -> tuple[dict, str]:
    if not text.startswith("---\n"):
        return {}, text
    head, body = text[4:].split("\n---\n", 1)
    return yaml.safe_load(head) or {}, body


def plain(markdown: str) -> str:
    """Markdown as the text of a description: no links, no code marks."""
    return re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", markdown).replace("`", "").replace("**", "")


def describe(body: str, name: str) -> tuple[str, str]:
    """The H1 and the one-sentence summary that every document opens with (AGENTS.md)."""
    title = re.search(r"^# (.+)$", body, re.M)
    summary = re.search(r"^> (.+)$", body, re.M)
    if not title or not summary:
        raise Problem(f"{name}: needs one H1 and a `>` summary under it")
    return plain(title[1]), plain(summary[1])


def leave_out(body: str, headings: list[str], name: str) -> str:
    for heading in headings:
        body, count = re.subn(rf"^## {re.escape(heading)}\n.*?(?=^## |\Z)", "", body, flags=re.M | re.S)
        if count != 1:
            raise Problem(f"{name}: no section '{heading}' to leave out; update LEFT_OUT")
    return body


def resolve(target: str, source: str, page: str) -> str:
    """Where a link in `source` leads on the site: to a page, to a copied image, or to GitHub."""
    if target.rstrip("/") == f"{URL}lpic-1/labs":
        here = posixpath.dirname(page) or "."
        return posixpath.relpath("lpic-1/labs.md", here)
    if re.match(r"[a-z][a-z0-9+.-]*:|/|#", target):
        return target
    path, _, anchor = target.partition("#")
    anchor = f"#{anchor}" if anchor else ""
    file = posixpath.normpath(posixpath.join(posixpath.dirname(source), path))
    if not (ROOT / file).exists():
        raise Problem(f"{source}: the link to {target} leads nowhere")
    here = posixpath.dirname(page) or "."
    for other, document in PAGES.items():
        dropped = {slug(heading) for heading in LEFT_OUT.get(document, [])}
        if document == file and anchor[1:] not in dropped:
            return posixpath.relpath(other, here) + anchor
    if Path(file).suffix in IMAGES:
        copy = f"media/{Path(file).name}"
        (SRC / "media").mkdir(exist_ok=True)
        shutil.copyfile(ROOT / file, SRC / copy)
        return posixpath.relpath(copy, here)
    kind = "tree" if (ROOT / file).is_dir() else "blob"
    return f"{GITHUB}/{kind}/main/{file}{anchor}"


def slug(heading: str) -> str:
    return re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")


def convert(body: str, source: str, page: str) -> str:
    """GitHub's Markdown to what Python-Markdown reads the same way, with the links resolved."""
    dropped = {slug(heading) for heading in LEFT_OUT.get(source, [])}

    def link(match: re.Match) -> str:
        target = match["target"]
        if target.startswith("#") and target[1:] in dropped:
            target = f"{GITHUB}/blob/main/{source}{target}"
        return match["open"] + resolve(target, source, page) + match["close"]

    def links(line: str) -> str:
        code: list[str] = []  # what looks like a link in inline code is none
        line = CODE.sub(lambda m: code.append(m[0]) or f"\0{len(code) - 1}\0", line)
        line = HTML_IMAGE.sub(r'![\2](\1){ width="\3" }', line)  # MkDocs resolves no HTML
        return re.sub(r"\0(\d+)\0", lambda m: code[int(m[1])], LINK.sub(link, line))

    lines: list[str] = []
    fenced = False
    indents: list[int] = []  # the columns where the text of the open list items begins
    for line in body.split("\n"):
        indent = len(line) - len(line.lstrip())
        item = None if fenced else LIST.match(line)
        if line.strip() and not fenced:
            while indents and indent < indents[-1]:
                indents.pop()
        # Nested content is as deep as the item's text on GitHub, and four spaces per level here.
        if indents and line.strip():
            line = " " * 4 * len(indents) + line[min(indent, indents[-1]) :]
        if item:
            before = lines[-1] if lines else ""
            if before.strip() and not indents and not LIST.match(before) and not before.startswith(" "):
                lines.append("")  # GitHub begins a list right under a paragraph
            indents.append(len(item[0]))
        if line.startswith(">") and lines and not lines[-1] and len(lines) > 1 and lines[-2].startswith(">"):
            lines += ["<!-- -->", ""]  # two quotes, which would become one
        if FENCE.match(line):
            fenced = not fenced
        elif not fenced:
            line = links(line)
        lines.append(line)
    return "\n".join(lines)


def write(page: str, meta: dict, body: str) -> None:
    file = SRC / page
    file.parent.mkdir(parents=True, exist_ok=True)
    head = yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=10_000)
    file.write_text(f"---\n{head}---\n{body}", encoding="utf-8")


# --- pages made from data ---------------------------------------------------------------------


def commands() -> list[dict]:
    """The slash commands, read by the parser the kernel routes with."""
    sys.path.insert(0, str(ROOT / "src"))
    from bashos.registry import load_registry

    registry = load_registry(ROOT)
    return [
        {
            "name": f"/{spec.name}",
            "loop": spec.loop,
            "what": spec.description,
            "args": split_front_matter((ROOT / f".claude/commands/{name}.md").read_text())[0].get("argument-hint", ""),
        }
        for name, spec in sorted(registry.items())
    ]


def topics() -> list[dict]:
    """The topics of LPIC-1, with their number of questions, their notes and their labs."""
    course = ROOT / "lpic-1"
    objectives = tomllib.loads((course / "objectives.toml").read_text())
    found = []
    for number, topic in objectives.items():
        labs = []
        for task in sorted(course.glob(f"labs/{number}.*/task.md")):
            meta, body = split_front_matter(task.read_text())
            labs.append({"name": task.parent.name, "title": describe(body + "\n> -", str(task))[0], "machines": meta["machines"]})
        found.append(
            {
                "number": number,
                "title": topic["title"],
                "exam": "101" if int(number) <= 104 else "102",
                "questions": sum(value["weight"] for value in topic.values() if isinstance(value, dict)),
                "page": next(page for page in PAGES if page.startswith(f"lpic-1/{number}-")),
                "labs": labs,
            }
        )
    return found


def commands_page(found: list[dict]) -> str:
    rows = "\n".join(
        f"| [`{c['name']}`]({GITHUB}/blob/main/.claude/commands/{c['name'][1:]}.md) | {c['what']} | {c['args']} | `{c['loop']}` |"
        for c in found
    )
    return (SITE / "pages" / "commands.md").read_text().replace("{{ commands }}", rows)


def labs_page(found: list[dict]) -> str:
    parts = []
    for topic in found:
        parts.append(f"## {topic['number']} {topic['title']}\n")
        parts.append("| Lab | What you do | Machines |\n| --- | --- | --- |")
        for lab in topic["labs"]:
            place = f"{GITHUB}/tree/main/lpic-1/labs/{lab['name']}"
            parts.append(f"| [{lab['name']}]({place}) | {lab['title']} | {lab['machines']} |")
        parts.append("")
    text = (SITE / "pages" / "lpic-1" / "labs.md").read_text()
    return text.replace("{{ labs }}", "\n".join(parts)).replace("{{ count }}", str(sum(len(t["labs"]) for t in found)))


# --- the build --------------------------------------------------------------------------------


def stage() -> None:
    shutil.rmtree(SRC, ignore_errors=True)
    shutil.copytree(SITE / "assets", SRC / "assets")
    for picture in ("favicon.svg", "mascot.svg"):
        shutil.copyfile(ROOT / "src/bashos/gui/web" / picture, SRC / "assets" / picture)
    for script in ("fleet-feedback-capture.js", "fleet-feedback.js"):
        shutil.copyfile(ROOT / "public" / script, SRC / "assets" / script)

    known = {"commands": commands(), "topics": topics()}
    listing = []

    for page, source in PAGES.items():
        meta, body = split_front_matter((ROOT / source).read_text(encoding="utf-8"))
        title, description = describe(body, source)
        body = convert(leave_out(body, LEFT_OUT.get(source, []), source), source, page)
        write(page, {"title": title, "description": description, "source": source}, body)
        listing.append((page, title, description))

    made = {"commands.md": commands_page(known["commands"]), "lpic-1/labs.md": labs_page(known["topics"])}
    for file in sorted((SITE / "pages").rglob("*.md")):
        page = file.relative_to(SITE / "pages").as_posix()
        source = f"site/pages/{page}"
        meta, body = split_front_matter(made.get(page) or file.read_text(encoding="utf-8"))
        if page == "index.md":
            meta |= known  # the front page draws these (theme/home.html)
        else:
            title, description = describe(body, source)
            meta = {"title": title, "description": description} | meta
        write(page, meta | {"source": source}, body)
        listing.append((page, meta["title"], meta["description"]))

    llms(listing)


def llms(listing: list[tuple[str, str, str]]) -> None:
    """llms.txt: the site in one file, for a reader that is a program."""
    lines = []
    for page, title, description in sorted(listing, key=lambda entry: (entry[0] != "index.md", entry[0])):
        if page == "index.md":
            lines += [f"# {title}\n", f"> {description}\n", "## Pages\n"]
        else:
            address = URL + re.sub(r"(index)?\.md$", "", page).rstrip("/") + "/"
            lines.append(f"- [{title}]({address}): {description}")
    (SRC / "llms.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--serve", action="store_true", help="preview on http://127.0.0.1:8001/bashos/")
    arguments = parser.parse_args()
    try:
        stage()
    except Problem as problem:
        print(f"site: {problem}", file=sys.stderr)
        return 1
    command = ["serve", "--dev-addr", "127.0.0.1:8001"] if arguments.serve else ["build", "--strict"]
    return subprocess.call([sys.executable, "-m", "mkdocs", *command, "--config-file", str(SITE / "mkdocs.yml")])


if __name__ == "__main__":
    raise SystemExit(main())
