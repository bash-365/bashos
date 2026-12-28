# Get started

> Install bashOS, check that it can reach a model, and run a first command, with a dry run before anything is sent.

## What you need

- Linux or macOS, with Git and Python 3.11 or later.
- [OpenCode](https://opencode.ai), the engine that runs every command: `npm i -g opencode-ai`, or `curl -fsSL https://opencode.ai/install | bash`.
- A [Claude Code](https://claude.com/claude-code) login. bashOS finds it by itself, so you need no API key. Without one, set `ANTHROPIC_API_KEY`.

## Install

```bash
git clone https://github.com/bash-365/bashos.git
cd bashos
./bin/bashos doctor
```

The first start creates a virtual environment in `.venv`, which takes a minute. `doctor` then shows which login and which engine it found, without calling a model.

## See what would happen

```bash
./bin/bashos run -n "count unique IPs in access.log"
```

`-n` is a dry run: it shows which command your words lead to, and the prompt that would be sent. Nothing leaves your computer.

## Run it

```bash
./bin/bashos run /explain "rsync -avz --delete src/ host:/dst"
./bin/bashos run /sh list the 5 largest files
./bin/bashos run -x /sh list the 5 largest files
```

With `-x`, bashOS shows the command, asks you, and then runs it. Without it, bashOS only answers.

## Stay in it

| You want | Start |
| --- | --- |
| Windows in your terminal | `./bin/bashos` |
| Windows in your browser | `./bin/bashos gui` |
| One answer, also in a script | `./bin/bashos run …` |

All three use the same kernel and the same policy: the agent can look at your computer, but it cannot change it.

## Where next

- [All commands](commands.md), and what each one is for.
- [A tour of the desktop](desktop-tour.md), with pictures.
- [How it works](harness.md), from the line you type to the answer.
- [LPIC-1](https://bash-365.github.io/bashos/lpic-1/), if you would rather know the commands yourself.
