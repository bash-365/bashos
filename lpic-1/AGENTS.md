# lpic-1

> How to change the LPIC-1 course: its layout, its tests, and how to write a lab.

[README.md](README.md) is for the person who studies. This file is for whoever changes the course, and adds to the rules in [bashOS's AGENTS.md](../AGENTS.md). The paths here are relative to `lpic-1/`. Why the course lives in this repository: [ADR 0007](../docs/adr/0007-lpic-1-course.md).

## Layout

| Path | What lives there |
| --- | --- |
| `lab` | The only command: machines, labs, self-test. Bash |
| `objectives.toml` | LPI's objectives, with weights and terms. The rest is checked against it |
| `notes/` | One file per topic, one `## <number>` section per objective. `notes/figures/` holds diagrams and the stylesheet the site adds after study builds |
| `tools/enhance.py` | After study builds the site, turns figure fences and `<details>` drill-downs into HTML, because study shows raw HTML as text |
| `labs/<objective>-<name>/` | `task.md`, `setup.sh`, `check.sh`, `solution.sh` |
| `labs/lib.sh` | Functions for the lab scripts. `lab` sends it ahead of each one |
| `quiz/` | The questions, one file per exam, and the program that asks them |
| `tools/course.py`, `tools/site`, `study.lock` | The course as one file, the website made of it, and the release of [study](https://github.com/bash-365/study) that makes it |
| `env/<machine>/` | The image of each practice machine. `env/vm/vm` runs QEMU in its container |
| `tools/check` | Static checks: ShellCheck, coverage of the objectives, links |
| `agents/` | The harness for local agents: `agent.py` (jobs), `bench.py` (machines and gates), `server.py` (the agent's tools), `agents.toml`, `briefs/` |
| `agents/pupil.py` | The harness for a local model that takes the course: `shelf.py` (database, search, skills), `workbook.py` (exercises, dataset), `train/` (an adapter) |
| `.lab/` | Not in git: VM disks, the SSH key of the VM, progress. In `~/.local/state/bashos/lpic-1` when this directory is read-only |

## Tests

```bash
tools/check                 # seconds
./lab selftest              # every lab, about a minute; or name some: ./lab selftest 103.7 104
LPIC1_JOBS=4 ./lab selftest # fewer at once, for a machine with little memory
```

The self-test gives each lab fresh machines of its own, and never touches yours. The check has to fail after the setup, pass after the solution, and fail again after a second setup. It also lists what a check finds true before any work was done. That is right for "leave this alone", and a mistake for anything else.

A change is done when both pass. The `lpic-1` workflow runs them on GitHub, and `make test` includes the checks that need only Python, and the tests of the two harnesses (`tests/test_lpic1_agents.py`, `tests/test_lpic1_pupil.py`).

## The website

The course is a website at https://bash-365.github.io/bashos/lpic-1/, made from the files here by [study](https://github.com/bash-365/study), the platform that the LSAT course uses too ([ADR 0011](../docs/adr/0011-the-course-on-a-shared-platform.md)). There is nothing to write for it: change the notes, questions and labs. A diagram is a ` ```figure ` fence whose first line is the name of a file in `notes/figures/`. A command drill-down is a `<details>` block. study escapes HTML, so `tools/site` runs `tools/enhance.py` after the build and turns those two patterns into the page.

```bash
tools/course.py > course.json     # the whole course in the format study/course/v1
tools/site <directory>            # the site; needs Node 22 or later
STUDY=<study>/dist tools/site ... # with your own build of study, to try a change there
```

- `study.lock` pins a release by its checksum. A new one is a change of its own: look at the site before you commit it.
- A reader's progress is stored under the ids of the questions, which come from their text. A question with a changed `ask` counts as a new one.
- What only this course needs is no reason to change study. What every course could use goes there.

## Writing a lab

- `task.md` begins with its machines (`machines: debian rocky`; the scripts run on the first one). Say what the result must be, not which command to type, and end with a line of hints.
- `setup.sh` runs as root, must work on a used machine, and has to undo what a solution does. Put files back with `original`.
- `check.sh` runs as root, and ends with `finish`. Check the result, and accept every right way to get there: `ok 'what is right' 'expression'`.
- `solution.sh` runs as `student`, and is meant to be read. Its comments say why.
- Setup and solution run with `bash -e`; a check goes on after an error. All have the PATH of a login shell. On Debian, `student` has no `/sbin`.
- Lab scripts are only for the practice machines. Write `"${S:?}/file"` in every `rm`, so that a script started by accident elsewhere stops.
- Use the `vm` for what a container cannot do honestly: booting, disks, kernel modules, the clock, negative nice values, limits on processes.

## Agents that change the course

`./lab agent` lets a coding agent on your computer work on the course. The agent's own program thinks. The harness prepares the work, checks every claim and every change, and opens the pull request.

```bash
./lab agent review 103.7                  # read the notes, questions and labs, and list what is wrong
./lab agent test 103.7                    # do the lab from its task alone, and try to fool its check
./lab agent improve 103.7                 # both, and then fix what they found; --from <job> takes the findings of a job
./lab agent improve 103.7 --note "..."    # fix this instead
./lab agent expand 106.3 --note "..."     # add a lab for an objective
./lab agent again <job> "..."             # another round, for what a person or GitHub said about it
./lab agent pr <job>                      # push the branch, and open a draft pull request; or --pr above
./lab agent jobs                          # all jobs; show <job> has the details, drop <job> removes it
```

An objective can also be a topic: `review 103` does all of its objectives, one after the other. Run it where Podman works, not in a sandbox such as the terminal of a Flatpak editor.

What the harness makes sure of:

- **A finding is replayed.** Who says that a check is too strict or too lax has to give the commands that show it. They run again in a fresh machine, and a finding that does not hold is dropped. After a fix, the same commands have to end the other way.
- **A change passes the gates**, in this order: only files of its objective changed, `tools/check`, the self-test of the changed labs, the replayed findings. A failure goes back to the agent, at most `--rounds` times (3). Then a new agent does each changed lab from its task alone, and another one reads the change. `--quick` leaves these two out.
- **An agent cannot change its judge.** `lab`, `tools/`, `env/`, `labs/lib.sh`, `objectives.toml`, `quiz/quiz.py` and `agents/` are off limits, and nothing from the agent's copy runs before that is checked. Change those files yourself.
- **An agent has no shell on your computer.** It has file tools, and the tools of `agents/server.py`, whose commands run in practice machines of their own. Yours are not touched.
- **Your files stay as they are.** A change is made in a Git worktree in `~/.local/state/bashos/lpic-1-agents/`, on a branch of its own that starts from `origin/main`.
- **A person decides.** Nothing is pushed before `pr` or `--pr`. The pull request is a draft, says what is still open, and is never merged by the harness.

The agent is Claude Code. `--agent codex` takes Codex, and `agents/agents.toml` describes both. Your own go in `~/.config/bashos/lpic-1-agents.toml`, for example Claude Code with a model on your own computer:

```toml
[local]
like = "claude"
program = ["env", "ANTHROPIC_BASE_URL=http://127.0.0.1:11434", "ANTHROPIC_AUTH_TOKEN=ollama", "claude", "-p"]
model = "qwen3:8b"
```

A new entry must keep the agent away from a shell on your computer and from the web. When agents keep getting something wrong, change the brief in `agents/briefs/`, or add a gate.

## A local model as the reader

`./lab pupil` lets a small model on your computer take the course. It gets a task and the section of the notes that fits, writes one script, and the check says what is missing. A person fills a gap in the notes with a guess or a search. A small model fails there, every time, so it shows where the text lacks something. It costs no money, and takes minutes.

```bash
./lab pupil labs --read --tries 1 --repeat 3     # do the labs with the notes open; --look lets it see the machine first
./lab pupil gaps <run>                           # what is still missing, lab by lab, and how often
./lab pupil show <run> <lab>#0                   # what it was told, what it wrote, what came of it
./lab pupil compare 104.1 108.1                  # after an edit, before the commit: the same labs with the old and the new text
./lab pupil labs --part test --read              # the other half: does it help where nobody looked?
./lab pupil quiz                                 # the questions; they are too easy to steer by
```

How to use it on the notes:

1. **Take a point that is missing nearly every time**, and read what the model wrote. Is the note, the task or the check to blame? If the note already says it, leave it: more text does not help, and somebody has to read it.
2. **Make the smallest addition that a person would want too.** What worked was a complete command or a few lines of a file, with other names than the lab's. A clause inside a paragraph mostly changed nothing.
3. **Run a new command in a machine before you write it down.** Two of the first examples did not work.
4. **Keep an edit only if `compare` shows a gain**, or if it fills a gap for a person. One lab moves by 20 points by chance: look at the sum and at its margin.
5. **Never write the answer of a lab into the notes.**

Objectives with an odd second number (103.7) are `dev`: tune on them. The even ones are `test`: measure there, once, and never read its scripts to change a text. Labs whose head says `internet: yes` are left out, as nobody has read the scripts that run.

The default is `qwen3:8b` on Ollama. `--api openai --url ... --at-once 8` takes llama.cpp's server, which answers several at once and is four times as fast. Runs are in `pupil.db`, in the directory of the agents' jobs. The fleet's hub runs the test half as the eval set `lpic1-labs`.

**Skills.** `./lab pupil skills ~/.claude/skills` writes the notes as ten skills for coding agents, one for each topic, with a page for each objective. They are made from the notes, so there is no second text: change the notes, and write them again.

**Training.** An adapter for the model learns from exercises that an open-weight model wrote and solved on this computer:

```bash
./lab pupil exercises --count 200                # writes them, does each four times, and keeps what a machine verified
./lab pupil dataset first --author qwen3:8b=sha256:... --licence Apache-2.0
agents/train/run <base.gguf> <dataset> <output>  # an adapter, on an AMD card; it needs the whole card
```

No text of the course goes into an example, and none from a hosted model. The course was written with one, and the fleet does not train on that. `dataset` drops every example that shares eight words in a row with the course. The seeds are LPI's commands of the odd objectives, so the even labs can judge an adapter. A machine proves that a result fits its task, and not that the task is true: read a sample before you train. qwen3:8b invented settings that do not exist, and qwen2.5:14b wrote better exercises. Ollama does not load adapters: serve it with `llama-server --lora adapter.gguf`, and compare the even labs without and with it. The first one did not help, and did harm with the notes open ([ADR 0010](../docs/adr/0010-a-local-model-takes-the-course.md)). Its records are in `agents/train/records/first`; the data and the adapter stay on the computer.

## Conventions

- An objective has at least three times as many questions as its weight, as a mock exam draws as many as the weight. Write your own; never copy questions from real exams or from sites that sell them.
- Write in plain, short sentences: many readers take the exam in their second language.
- `lab` calls itself `$LPIC1_COMMAND` in its messages, as `bashos lpic-1` starts it too.
- The public site shows the notes, questions and labs, and of `README.md` only the section about working in a machine. How to study with the site is in `START` in `tools/course.py`.
- The two working lifehacker.dev articles on topics 103 and 105 are linked at the bottom of those notes and in `README.md`. Other companion pages are linked only while they resolve; `tools/check` rejects the URLs that currently return 404, and a scheduled workflow checks the remaining external links.
- After LPI publishes new objectives, update `objectives.toml` first. `tools/check` then lists what is missing.
