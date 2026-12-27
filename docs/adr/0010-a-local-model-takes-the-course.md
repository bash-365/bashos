# ADR 0010 — A local model takes the LPIC-1 course, and its failures improve the text

> `bashos lpic-1 pupil` lets a small model on this computer do the labs with the notes open. What it gets wrong shows what the text lacks, a comparison decides whether an edit stays, and the same machines verify the exercises that a small adapter is trained on.

- **Status**: proposed
- **Date**: 2026-12-26
- **Deciders**: the maintainer (asked for it 2026-12-26; ratified by merging this PR)
- **Related**: [ADR 0007](0007-lpic-1-course.md), [ADR 0009](0009-agents-on-the-course.md), [lpic-1/AGENTS.md](../../lpic-1/AGENTS.md), [the constitution](../constitution.md) §2 and §4

## Context

The course has notes, 41 labs whose checks a program runs, and 120 questions. Two readers use it: a person who prepares for the exam, and a small model that should learn to administer this machine. Nobody could say which sentence of the notes helps either of them. A model with 8 billion parameters answered 67 of 72 questions right, and finished 2 of 22 labs. It knows the subject, and cannot carry it out.

## Decision

1. **One text for both readers.** The notes and the README are the only source. The model gets the section that fits its task, found by a word search. Skills for coding agents are written from the notes by a command, and not kept in the repository.
2. **The pipeline is fixed, and no loop.** The task, a look at the machine if asked for, a script, the check's verdict, at most three scripts. The model only writes text and cannot ask for a step more, so rule 1 of `AGENTS.md` holds.
3. **What a model writes runs only in practice machines without internet**, with a time limit, and every try goes into an SQLite database.
4. **Labs measure, questions do not.** A result is the share of the work that the checks find done. `compare` runs the committed text and the edited one side by side, with the same seeds, and gives the gain with its margin.
5. **Two halves.** Texts are tuned on the labs of the odd objectives. The even ones are measured, and their scripts are not read. The hub runs that half as the eval set `lpic1-labs`.
6. **An edit is as small as it can be**, and stays if it pays or if a person needs it.
7. **Training uses only what an open-weight model wrote on this computer and a machine verified.** The course was written with a hosted model, so none of it goes into an example. A dataset has a manifest, a search for copies of the course and one for secrets. Data and adapters stay on the computer.

## What it showed

With qwen3-8b, one script for each lab, and the notes open:

| Labs | Before | After | Gain, with two standard errors |
| --- | --- | --- | --- |
| Odd, used for tuning (22, twice each) | 40% | 62% | +23 ± 11 points |
| Even, never looked at (16, three times each) | 28% | 45% | +17 ± 7 points |

- **The gain on the even half comes from six lines in the README** about working in any machine: none of its own sections was edited.
- **Whole commands and lines of a file helped, and clauses in a paragraph did not**: +12 ± 5 points against +6 ± 5 for the same facts, on the 14 labs concerned.
- **Two examples were wrong** before a machine tried them. chrony refuses a comment behind a directive.
- Few labs are finished in one try: 8 of 44 and 2 of 48 after the edits.

The first adapter did not help. qwen2.5:14b wrote 399 exercises, a machine verified solutions to 81 of them, and an adapter for qwen3-8b learned from 132 of those 146 solutions in five minutes, with 27 Wh. Its loss on the other 14 fell from 0.75 to 0.30, and the labs did not follow. These are runs of their own, and a run moves by some points, so the 48% below is not the 45% above:

| Labs, one script each | Without the adapter | With it | Difference, with two standard errors |
| --- | --- | --- | --- |
| Even, notes closed (16, three times each) | 31% | 31% | 0 ± 6 points |
| Even, notes open (16, three times each) | 48% | 41% | −7 ± 5 points |
| Odd, notes closed (22, twice each) | 32% | 37% | +5 ± 8 points |

- **It is not used.** Better text gave more than this training.
- The likely reason for the loss with open notes, which nobody has tested: the examples hold a task and no text to read, because no text of the course may go into one.
- The next try needs more exercises, and pages in the examples that may be used, such as the manual pages of the practice machines. The records of this one are in [lpic-1/agents/train/records/first](../../lpic-1/agents/train/records/first/manifest.json).

## Consequences

**Positive**

- A change to the notes can be measured in minutes, without cost and without a person who has never seen the course.
- A failed check now names the section to read, which helps a person as much.

**Negative**

- What helps this model may not help a person. The margin of `compare` says nothing about that, so a person still reads every edit.
- One model on one card. Another model may stumble elsewhere.
- Notes grow. Each addition has to be read by everybody, which is why the rule asks for the smallest one.

## Alternatives considered

- **Skills written for the model, next to the notes**: two texts drift apart, and the model gained as much from the notes. Rejected.
- **Let the model think first**: twelve times slower, and better in one lab of six. Off by default.
- **An agent loop for the model**: OpenCode owns loops. The fixed steps are enough to see where the text fails. Rejected.
- **Train on the course itself**: it would teach the answers, and it was written with a hosted model. Rejected.

## Supersedes / Superseded by

- Supersedes: none
- Superseded by: none
