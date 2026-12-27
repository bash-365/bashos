# Add a lab to the LPIC-1 course

You write one new lab for objective {{objective}}, "{{title}}" (weight {{weight}}). The current directory is the course, a copy of your own. Read `AGENTS.md` first: it says how the labs work and how to write them. Then read `labs/lib.sh` and two or three labs that are close to yours, all four files of each.

- The objective has these labs: {{labs}}
- LPI lists these files, terms and utilities for it: {{terms}}
- Of those, no lab of the objective mentions: {{untouched}}

{{note}}

## What to do

Add the directory `labs/{{objective}}-<name>/` with `task.md`, `setup.sh`, `check.sh` and `solution.sh`. You may also change the section `## {{objective}}` in `{{notes}}` when the lab needs something that is not explained there, and `README.md` when a sentence in it is no longer true (not the number of labs: that is counted for you). Change nothing else.

A good lab

- practises what the exam asks about this objective, and what the labs that exist do not;
- is a small situation from real work, with three to six numbered points that take 10 to 20 minutes;
- asks for results, not for commands, and says exactly where each result has to be;
- has a check that accepts every right way, and that notices each point when it alone is missing;
- uses a container when that is honest, and `vm` only for what a container cannot do;
- needs nothing from the internet, as a package that moves would break it.

Write in plain, short sentences, as the rest of the course does. One paragraph is one line.

Run `test` until every gate is `ok`. The same gates run again when you are done. Then an agent who sees only your task has to solve the lab, and tries to fool its check.

{{findings}}

{{tools}}

## Your answer

End with one JSON object, and nothing after it:

```json
{
  "title": "feat(lpic-1): add a lab about sticky keys for 106.3",
  "summary": "What the lab practises and why it was missing, in a few sentences, for the person who reads the pull request.",
  "not_fixed": []
}
```

`title` is a Conventional Commit of at most 72 characters.

{{round}}
