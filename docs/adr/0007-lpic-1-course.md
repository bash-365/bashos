# ADR 0007 — The LPIC-1 course lives in bashos, as lpic-1/

> A course for the LPIC-1 certification (notes, practice machines, labs that check themselves, mock exams) joins this repository as a self-contained directory, beside one-os and chui.

- **Status**: proposed
- **Date**: 2026-12-24
- **Deciders**: the maintainer (decided 2026-12-24; ratified by merging this PR)
- **Related**: [ADR 0004](0004-one-os.md) (the same choice for one-os), [ADR 0008](0008-public-site.md), [lpic-1/README.md](../../lpic-1/README.md)

## Context

The course began on 2026-12-24 as a repository of its own, on one machine and with no remote. The fleet's `bamr87` account holds at most 42 repositories, and a new one needs another to be folded in. The course also has a natural place: bashOS answers questions about the terminal, and the course teaches a person to answer them alone. That serves the first mission of the [constitution](../constitution.md), which counts the general public among those bashOS is for.

## Decision

1. **The course moves into this repository as `lpic-1/`**, copied as it stood in its only commit. There was no history worth a merge.
2. **It stays self-contained.** It needs Podman, Bash and Python, and nothing of bashOS. Nothing in `src/bashos/` imports it, and it never widens `opencode/policy.py` or gives a loop a tool.
3. **`bashos lpic-1 …` starts it**, dispatched before the virtual environment like one-os. `lpic-1/lab` keeps working on its own.
4. **Its tests are split by what they need.** `make test` checks the coverage of the objectives and the launcher, `make lint` adds ShellCheck, and the `lpic-1` workflow runs every lab in real machines when `lpic-1/**` changes.

## Consequences

**Positive**

- One place to clone for the runtime and the course, and one public site for both.
- The course gets this repository's checks, and its labs are proven on every change.

**Negative**

- About 200 small files more, most of them the four files of each lab.
- LPI replaces its objectives every few years. The course has to follow, or say which version it covers; it names version 5.0 now.

## Alternatives considered

- **A repository of its own**: needs another repository to be folded in, for a course that one directory holds. Rejected.
- **A part of `docs/`**: the labs are programs with tests, not documents. Rejected.

## Supersedes / Superseded by

- Supersedes: none
- Superseded by: none
