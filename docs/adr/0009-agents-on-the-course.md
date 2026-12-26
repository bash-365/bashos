# ADR 0009 — Local agents work on the LPIC-1 course through a harness that judges them

> `bashos lpic-1 agent` lets a coding agent on the maintainer's computer review, test, improve and expand the course. Programs decide whether its work holds, and a person decides whether it is merged.

- **Status**: proposed
- **Date**: 2026-12-26
- **Deciders**: the maintainer (asked for it 2026-12-26; ratified by merging this PR)
- **Related**: [ADR 0007](0007-lpic-1-course.md), [lpic-1/AGENTS.md](../../lpic-1/AGENTS.md), [the constitution](../constitution.md) §2 and §4

## Context

The course has 41 labs, notes for 42 objectives and 120 questions, and one person to look after them. The self-test proves that a lab accepts its own solution. It cannot tell whether a check refuses another right way, or lets half the work pass, or whether a sentence is true. An agent can look for that, but it also reports problems that do not exist, and when it is told to make a test pass, it may change the test.

## Decision

1. **The harness is `lpic-1/agents/`**, started with `./lab agent`. It needs what the course needs, plus Git and, for pull requests, `gh`. Nothing in `src/bashos/` imports it.
2. **It has no reasoning loop.** It starts a coding agent that is installed (`agents.toml`), as a person would, and that program owns its loop. bashOS's own loops, their policy and the engine are not involved and get no new tool.
3. **The agent has file tools and practice machines, and no shell on the computer.** An MCP server offers `start`, `run`, `check` and `test`; their commands run in containers and a VM that belong to the job.
4. **Programs judge.** A claim about a check counts only after its commands were replayed in a fresh machine. A change counts only after four gates: scope, static checks, self-test, and the replay of what it was meant to fix. The files that do the judging are out of scope for every job.
5. **Then other agents look.** One does the lab from its task alone, and one reads the change. They see neither the author's session nor each other's.
6. **Publishing is a step of its own.** `pr` pushes one branch and opens a draft. The harness has no code that merges, force-pushes or pushes to `main`.

## Consequences

**Positive**

- A finding comes with commands that anybody can run, and a pull request with what was observed.
- Any agent that can run without a person, and speaks MCP, can be used.

**Negative**

- A change costs several agent sessions. Each has a time limit and, with Claude Code, a spending limit.
- What the gates cannot decide, such as whether a sentence in the notes is true, still depends on a model and on the person who reads the pull request.
- The options that keep an agent from a shell belong to its program, and can change with it. A test guards those of Claude Code.
- Codex can read the whole disk in its sandbox, so its blind test is less strict.

## Alternatives considered

- **bashOS's own loops**: they may not write or reach a machine, by rule. Rejected.
- **A workflow on GitHub**: spends a shared credential unattended, and the labs need KVM. The `lpic-1` workflow already repeats the gates there. Rejected for now.
- **Give the agent a shell and good instructions**: simpler, but then an instruction in a file, or a mistake, can reach the computer, and the agent can change what judges it. Rejected.

## Supersedes / Superseded by

- Supersedes: none
- Superseded by: none
