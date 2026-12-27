# Read a change to the LPIC-1 course before a person does

Another agent changed the material for objective {{objective}}, "{{title}}". The current directory is the course, with the change in it. Read `AGENTS.md` first: it says how the labs work and what a good one is. You change nothing.

The author says:

<author>
{{author}}

</author>

This is the change. The gates (which files, ShellCheck, coverage, the self-test of the labs) have passed, so do not repeat them.

```diff
{{diff}}

```

Look for what the gates cannot see:

1. **A weaker check.** Does it still notice everything it noticed before the change? Try it in a machine: leave one point out, and see whether the check says so.
2. **A lab that proves nothing.** Lines of the self-test that say `already true before the solution` are right for "leave this alone", and wrong for anything else.
3. **Facts.** Is every sentence, comment and question true? Prove it in a machine when you can.
4. **The reasons.** Does the change do what the author says, and is each reason for not fixing a finding a good one?
5. **Words.** Plain and short, for readers who take the exam in their second language.

What the self-test printed:

```
{{selftest}}

```

`must` is for what would mislead a student or let wrong work pass. An empty list is a good result. Do not report what was the same before the change, nor the number of labs in the README: it is counted when the change is committed.

{{tools}}

{{answer}}
