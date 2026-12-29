# ADR 0011 — The LPIC-1 course is a website on a platform that other courses share

> The course gets a website with practice, mock exams, spaced review and progress. study, a small program in a repository of its own, makes it from the course's files, and makes the LSAT site of law-ai too.

- **Status**: proposed
- **Date**: 2026-12-27
- **Deciders**: the maintainer (asked for one learning platform across the fleet, and chose a repository of its own for it; ratified by merging this PR)
- **Related**: [ADR 0007](0007-lpic-1-course.md), [ADR 0008](0008-public-site.md), [lpic-1/AGENTS.md](../../lpic-1/AGENTS.md)

## Context

The public site showed the notes and a list of the labs. The questions and mock exams were only in the terminal, so a person needed Linux with Python and a copy of the repository to answer one. The fleet's other course, for the LSAT, had a website with practice, explanations and progress, built for that test alone.

## Decision

1. **The course's website is made by [study](https://github.com/bash-365/study)**, which turns one course file into a static site. That repository has the format, the reasons for building it, and what was looked at before.
2. **The notes, questions and labs stay the only source.** `lpic-1/tools/course.py` writes the course file from them, and nobody edits it.
3. **`lpic-1/study.lock` pins a release by its SHA-256.** `lpic-1/tools/site` downloads it, compares the checksum and runs it. It needs Node, and no npm: nothing of the platform is installed or built here.
4. **The site replaces the notes in the MkDocs site**, at the same address, `lpic-1/`. The old address of each topic leads to its place in the guide, also with an anchor. The front page and every other document stay with MkDocs.
5. **The terminal stays complete.** `./lab quiz` and `./lab exam` ask the same questions, and the labs run only there.
6. **An objective has at least three times as many questions as its weight.** A mock exam draws as many as the weight, so a third one can still differ from the first two.

## Consequences

**Positive**

- A person can study on a phone, without Linux and without an account. Progress stays in their browser.
- Both courses of the fleet work the same way, and an improvement of the platform is made once.

**Negative**

- Building the site needs Node and, once for each release, the internet. [ADR 0008](0008-public-site.md) had refused a second toolchain. This one is a single file that is not installed.
- The search of the bashOS site no longer finds the notes. The course has a search of its own.
- The website cannot check a lab. The reader marks it as done.

## Alternatives considered

- **More MkDocs pages with a script for the questions**: a third way to practise in the fleet, next to the terminal and the LSAT site. Rejected.
- **The platform in this repository**: law-ai would depend on bashOS for its site. Rejected by the maintainer's choice.

## Supersedes / Superseded by

- Supersedes: none. It narrows ADR 0008, whose site no longer renders the notes.
- Superseded by: none
