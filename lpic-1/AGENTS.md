# lpic-1

> How to change the LPIC-1 course: its layout, its tests, and how to write a lab.

[README.md](README.md) is for the person who studies. This file is for whoever changes the course, and adds to the rules in [bashOS's AGENTS.md](../AGENTS.md). The paths here are relative to `lpic-1/`. Why the course lives in this repository: [ADR 0007](../docs/adr/0007-lpic-1-course.md).

## Layout

| Path | What lives there |
| --- | --- |
| `lab` | The only command: machines, labs, self-test. Bash |
| `objectives.toml` | LPI's objectives, with weights and terms. The rest is checked against it |
| `notes/` | One file per topic, one `## <number>` section per objective |
| `labs/<objective>-<name>/` | `task.md`, `setup.sh`, `check.sh`, `solution.sh` |
| `labs/lib.sh` | Functions for the lab scripts. `lab` sends it ahead of each one |
| `quiz/` | The questions, one file per exam, and the program that asks them |
| `env/<machine>/` | The image of each practice machine. `env/vm/vm` runs QEMU in its container |
| `tools/check` | Static checks: ShellCheck, coverage of the objectives, links |
| `agents/` | The harness for local agents: `agent.py` (jobs), `bench.py` (machines and gates), `server.py` (the agent's tools), `agents.toml`, `briefs/` |
| `.lab/` | Not in git: VM disks, the SSH key of the VM, progress. In `~/.local/state/bashos/lpic-1` when this directory is read-only |

## Tests

```bash
tools/check                 # seconds
./lab selftest              # every lab, about a minute; or name some: ./lab selftest 103.7 104
LPIC1_JOBS=4 ./lab selftest # fewer at once, for a machine with little memory
```

The self-test gives each lab fresh machines of its own, and never touches yours. The check has to fail after the setup, pass after the solution, and fail again after a second setup. It also lists what a check finds true before any work was done. That is right for "leave this alone", and a mistake for anything else.

A change is done when both pass. The `lpic-1` workflow runs them on GitHub, and `make test` includes the checks that need only Python, and the tests of the harness for agents (`tests/test_lpic1_agents.py`).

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

## Conventions

- An objective has as many questions as its weight. Write your own; never copy questions from real exams or from sites that sell them.
- Write in plain, short sentences: many readers take the exam in their second language.
- `lab` calls itself `$LPIC1_COMMAND` in its messages, as `bashos lpic-1` starts it too.
- The public site shows `README.md`, `notes/` and the list of labs ([site/README.md](../site/README.md)).
- After LPI publishes new objectives, update `objectives.toml` first. `tools/check` then lists what is missing.
