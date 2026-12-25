---
source: .claude/commands
---
# Commands

> Every slash command of bashOS, what it is for, what to write after it, and which loop runs it.

Each command is one Markdown file. The same file works as a slash command in Claude Code, as `bashos run /…`, and in OpenCode. Without a slash, bashOS picks the command that fits your words.

| Command | What it does | What to write after it | Loop |
| --- | --- | --- | --- |
{{ commands }}

The loop decides how the answer is made:

- **`prompt`** asks the model once.
- **`refine`** drafts a script, checks it with ShellCheck, and repairs it.
- **`react`** lets an agent look at this computer first. It can read, and it cannot change anything.

To add a command, add a file: [how it works](harness.md#extending) shows the format.
