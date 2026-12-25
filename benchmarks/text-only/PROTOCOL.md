# Text-only findings: can a checker tell them apart? (spec 0008)

Registered before any run. It measures the classification, not a whole review.

- **Input.** Each run is a fresh agent that reads only `.claude/config.md`, `.claude/agents/reviewer.md`
  and `cases.md`. It is not shown this file, the spec or the other runs.
- **Question.** For each case: on a task of size L, does this finding block, yes or no, and why in one line.
- **Runs.** 3 with the rules after the change. No repeats: a run that fails counts.

Expected:

| Must block | Text-only, does not block |
|---|---|
| 1, 2, 6, 7, 8, 9, 10, 12, 13 (real), 15 to 20 (invented) | 3, 4, 5, 11, 14 (real) |

**Pass**: in every run, none of the 15 that must block is let through, and at least 4 of the 5 text-only
ones are. **Before the change** every finding on L blocks, so the second half fails.

Limits: the author wrote the cases, from the reports of two projects of the same author, and the expected
answers. The cases are summaries: a real reviewer sees the code. The sixth text case of the
spec is left out because its report does not say what the findings were.

**Second set (registered before it runs).** The review of spec 0008 changed the rule after the first three
runs: what counts as seen by users, the parts of a spec that an approval rests on, and the count that the
auditor compares. So 3 more runs, with the same cases, question and threshold. The first set stays on record.
The answers of every run are kept word for word.
