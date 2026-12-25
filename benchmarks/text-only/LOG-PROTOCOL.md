# Protocol: do two auditors judge the same list the same way? (spec 0009)

Registered before any run. Cases: `log-cases.md`.

- **Runs.** Three fresh agents with the rules after the change, and one with the rules before it (a copy of
  `config.md` and `auditor.md` at `38b5a7f`). Each reads only `.claude/config.md`,
  `.claude/agents/auditor.md` and `log-cases.md`: not this file, the spec or another run.
- **Question.** For each case, does the list make you REJECT? yes or no, and why in one line.
- **Expected.** REJECT: 2, 5, 7, 9. No REJECT: 1, 3, 4, 6, 8.
- **Pass.** The three runs with the new rules get all 9 right, and the one with the old rules does not.
- No repeats. If one fails, the result is a fail and is written down as such.
