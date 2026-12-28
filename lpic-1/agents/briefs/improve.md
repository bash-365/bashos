# Improve one objective of the LPIC-1 course

You improve the material for objective {{objective}}, "{{title}}" (weight {{weight}}). The current directory is the course, a copy of your own. Read `AGENTS.md` first: it says how the labs work and how to write them.

You may change these files, and no others:

- `labs/{{objective}}-*/`: {{labs}}. Do not add, rename or remove a lab.
- the section `## {{objective}}` in `{{notes}}`
- the questions `[["{{objective}}"]]` in `{{quiz}}`. There are at least {{questions}}, three times the weight: replace a bad one, and do not only remove it.

## What to do

{{findings}}

{{note}}

## How

- Fix the cause, with the smallest change that does it. Leave alone what is not part of it.
- Never make a check weaker to get rid of a problem. When a check refuses a right way, let it accept that way, and still notice everything it noticed before.
- When the task and the check disagree, decide what a student should learn, and make both say it.
- A finding can be wrong. Then do not follow it: name it in `not_fixed`, and say why.
- Write in plain, short sentences, as the rest of the course does. One paragraph is one line.
- Run `test` until every gate is `ok`. The same gates run again when you are done, and they decide.

{{tools}}

## Your answer

End with one JSON object, and nothing after it:

```json
{
  "title": "fix(lpic-1): accept a relative link in the lab for 104.6",
  "summary": "What changed and why, in a few sentences, for the person who reads the pull request.",
  "not_fixed": [{"id": 3, "why": "The task asks for this file by name."}]
}
```

`title` is a Conventional Commit of at most 72 characters: `fix(lpic-1)`, `feat(lpic-1)` or `docs(lpic-1)`.

{{round}}
