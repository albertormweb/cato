# Cato-lite rules for any coding agent

Portable copy of the Cato-lite flow for hosts that do not read `.claude/`.
In Claude Code, `CLAUDE.md` and `.claude/` are the source; this file says the
same in one page.

## Who does what

- One agent writes the code.
- A reviewer checks the diff in a fresh session.
- On medium and large tasks, an auditor checks the result against the spec in
  another fresh session that saw none of the work.
- Only the human approves a spec or accepts a defect. Their decisions are the
  entries in `memory/human-ledger.jsonl`, never a line an agent wrote.

If your host has no subagents, run the reviewer and the auditor as separate,
new sessions, and give them only the spec, the diff range and the data to
check. On L the auditor also gets the text-only and test-only findings of the earlier
checks of the same spec since its last approval. Keep their text in
`memory/agent-log.md`, below each HANDOFF.

## The steps

1. **Size the spec**: S, M or L, as defined in `.claude/config.md`. When in
   doubt, the larger size.
2. **Before code, on M and L**, add to the spec: a table of premises checked
   against the code (`path:line`), the open decisions with options and a
   lean, and at least one end-to-end acceptance check written first and
   failing first (committed as expected failures until the build). Then ask
   the human to approve. If "Critical areas" in `.claude/config.md` still says
   `<none yet>`, propose a list from the code and ask too. The answer, also `none`, is
   the approval to write it there, citing its `HL-<n>`; then size the spec again.
   With no answer, leave the file as it is.
3. **Build** until the acceptance checks pass and `python tooling/check.py`
   passes. Commit with git.
4. **Check**: reviewer on every size; auditor on M and L after the reviewer
   passes.
5. **Close** only with the check passing, reviewer PASS, and on M and L an
   auditor APPROVE (or the human's ledger-recorded acceptance of its REJECT)
   and the spec approved by the human. Otherwise the task is
   `pending_human`. Findings are rated high, medium or low
   (`.claude/config.md`): on S and M only high and medium block; low ones go
   to `TECH-DEBT.md`, unaccepted, and are listed when closing. On L low ones
   block too, except the text-only and test-only ones. Each check reports how many of those it
   found, the writer corrects them before the auditor runs, and the auditor
   rejects if one is missing or uncorrected. Those that the approving auditor
   finds are corrected afterwards and listed when closing as not checked again.

6. **Release**: a change of the application that merges into the branch that
   publishes carries a version: the number and its `CHANGELOG.md` entry before
   the merge, the tag after it. The rule is section 6 of `.claude/flow.md`; the
   project's branch and version file are under `releases` in `.claude/check.json`.

## When nobody answers

If the human gives no decision on the spec, its open decisions or an
ambiguity, take the spec's lean (or the smallest option that fits the spec
and the ledger), record it in `memory/decisions.md` as `ASSUMED-<n>`, build,
run both checks, and end as `pending_human`. Never do this for the actions
below, for accepting an auditor REJECT, past a limit in `.claude/config.md`,
or for anything reverting the commits would not undo.

## Never without explicit human approval

- Merging to `master` or `main`
- Deleting files outside scratch directories
- Modifying `.claude/`
- Adding a dependency without saying why
- Touching credentials, `.env` or secrets
- Writing to a production database or calling a production service

To confirm a security finding, read the code or run an ordinary test on the
project's own local copy with invented data, never against a real site, a shared
environment or somebody else's system. A high or
medium one that cannot be confirmed blocks until it is corrected or the human
accepts it (`.claude/config.md`, "Security findings").

## Before writing code: the minimalism ladder

```
1. Does this need to exist?      → no: skip it
2. Already in this codebase?     → reuse it
3. Does the stdlib do it?        → use it
4. Native platform feature?      → use it
5. Already-installed dependency? → use it
6. Fits in one line?             → one line
7. Only then: the minimum that works
```

The ladder runs after understanding the problem, not instead of it. Validation
at trust boundaries, error handling, security and accessibility are never on
the chopping block.
