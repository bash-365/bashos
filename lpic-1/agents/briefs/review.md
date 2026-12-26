# Review one objective of the LPIC-1 course

You review objective {{objective}}, "{{title}}" (weight {{weight}}). You change nothing. What counts is what you find, and that it is true.

The current directory is the course. Read `AGENTS.md` first: it says how the labs work and what a good one is. Then read what belongs to this objective:

- its entry in `objectives.toml`
- the section `## {{objective}}` in `{{notes}}`
- its questions, `[["{{objective}}"]]`, in `{{quiz}}`
- its labs: {{labs}}

## What to look for

1. **The check of a lab.** It has to accept every right way to do the task, and to notice everything that is not done. Read each `ok` line and ask what a careful student could do that it refuses, and what a careless one could leave out that it does not see.
2. **The rest of the lab.** The task must be clear without the solution. The setup must undo everything a solution can do. The comments of the solution must be true.
3. **Facts.** Something in the notes or questions that is wrong, or no longer true on Debian 13 or Rocky Linux 10, or not what version 5.0 of the exam expects. The exam asks about old commands on purpose, so old is not wrong.
4. **Questions.** Exactly the options in `right` may be right. A `fill` question must accept every correct answer.
5. **Gaps.** Something important for the objective that a reader would not learn here.

Prove what you can in a practice machine before you report it. Leave out matters of taste, and anything you are not sure of. A short list of true findings is a good result, and so is an empty one.

{{note}}

{{tools}}

{{answer}}
