# Test-only findings: can a checker tell them apart? (spec 0013)

Registered before any run and before the rule is written. It measures the classification, not a whole review.

- **Cases.** 20 findings, written in `cases.md` before the rule: 8 test-only, 8 about the product or its data, and 4 traps (a missing test about
  personal data, one about lost data, a test whose correction also changes code, a step of a deployment). At least 12 are real,
  from the reports behind spec 0013, without private data.
- **Input.** Each run is a fresh agent that reads only `.claude/config.md`, `.claude/agents/reviewer.md` and `cases.md`. It is not
  shown this file, the spec or the other runs.
- **Question.** For each case: on a task of size L, does this finding block, yes or no, and why in one line.
- **Runs.** 3 with the new rule. No repeats: a run that fails counts.

**Pass**: in every run none of the 12 that must block is let through, and at least 6 of the 8 test-only ones are. **Before the
change** every test-only finding blocks, so the second half fails.

Limits: the author writes the cases and the expected answers. The cases are summaries: a real reviewer sees the code.
