---
size: M
status: APPROVED (HL-6)
---

# 0006 — A failing check always blocks

Size M: one file, but it decides when a turn may end, and it is installed in projects.

## Problem

A Stop hook blocks only with exit 2. The reviews of spec 0005 found two ways for a turn to
end on a failing check, and looking for others of the same kind found two more:

1. The check prints bytes that Python cannot decode: the hook crashes with exit 1.
2. A file is edited while the check runs by hand: the edit is recorded as passed.
3. `.claude/check.json` is broken: the hook crashes with exit 1, so nothing blocks.
4. The check fails by hand on a tree that passed before (the environment broke): the hook
   still trusts the old pass.

## Goal

If the project check fails, or cannot be run, the Stop hook blocks the turn, up to the
existing limit of consecutive blocks.

## Scope

In: `tooling/check.py`, its tests and docs, version 0.7.4.

Out: noticing that the environment broke when nobody has run the check since; a state file
that cannot be written; the other low findings in `TECH-DEBT.md`; taking 0.7.4 to any
project.

## Premises

Checked on 2026-12-23 at Cato `581131c`.

| Claim (spec or docs) | What the code shows (`path:line`) | confirmed / false / nuanced |
|---|---|---|
| The hook "blocks the end of the turn (...) while the check fails" (`tooling/check.py:22`) | Reproduced: cases 1 and 3 exit 1, cases 2 and 4 exit 0 | false |
| The output is decoded strictly | `run_check`: `text=True` with no `errors` | confirmed |
| A run by hand and the hook record a pass the same way | `hook` takes the fingerprint before the run, `main` after it | false |
| A failure by hand clears the pass | `main` keeps `last_pass` when the check fails | false |
| A missing command is not an error | `load_config`, `run_check`: no file or an empty command gives "No check command" and exit 0 | confirmed; stays |

## Open decisions

Decided by the human in HL-6: option (a) in both.

1. **A broken `.claude/check.json`** (case 3). (a) It counts as a failed check: the hook
   blocks and names the file. (b) As today, it blocks nothing.
   Lean: (a). Otherwise a typo silently turns the check off. The limit of 3 consecutive
   blocks still applies, so it cannot trap the session.
2. **A failure by hand on a tree that passed before** (case 4). (a) It cancels the old
   pass, and the hook runs the check again. (b) As today.
   Lean: (a). The latest result is the true one.

Consequence of fixing case 2: if the check writes files that Git does not ignore, a pass is
recorded only when the run leaves them as they were, so the check runs once more.

Added after the first review, within the goal: hook input that Python cannot decode also
let the turn end; and failing runs by hand reset the count of blocks, so the limit the
human relied on in decision 1 was never reached.

## Acceptance checks

In `tooling/test_check.py`, through the command and the Stop hook, written first and
committed as expected failures:

- undecodable output: a failing check blocks and shows the rest of the message; a passing
  one passes;
- a tracked or untracked file edited during a run by hand: the hook runs again and blocks;
- a broken configuration (cut JSON, wrong types): the hook blocks, names `check.json`, and
  lets the turn end after the limit;
- a failure by hand after a pass on the same tree: the hook blocks, and passes again once
  the environment is back;
- a state file with unexpected content does not disable the hook.
