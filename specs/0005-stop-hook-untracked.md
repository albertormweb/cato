---
size: M
status: APPROVED (HL-5)
---

# 0005 — The Stop hook sees edits to untracked files

Size M: one file, but it decides when a turn may end, and it is installed in projects.

## Problem

The Stop hook skips the project check when the tree is the same as at the last pass. For
files not yet added to Git it compares only the names. A new test that passed and was then
edited to fail does not make the check run again, so the turn ends on a failing test. The
auditor of spec 0004 found it; it is older than that spec.

## Goal

If the content of an untracked file changes after a pass, the Stop hook runs the check
again. If nothing changed, it still skips it.

## Scope

In: `tooling/check.py`, its tests and docs, version 0.7.3.

Out: ignored files; a mount that becomes empty while the tree stays the same; taking 0.7.3
to any project.

## Premises

Checked on 2026-12-23 at Cato `4e4dd18`.

| Claim (spec or docs) | What the code shows (`path:line`) | confirmed / false / nuanced |
|---|---|---|
| The hook skips the run when "the working tree is the same as at the last pass" (`tooling/check.py:23`) | `tooling/check.py:84-90`: untracked files count by name only | false |
| Edits to tracked files are seen | `tooling/check.py:82`: the full `git diff HEAD` is in the fingerprint | confirmed |
| The command run by hand sees the failure | `tooling/check.py:192`: it always runs the check; but its pass is also what the hook then trusts | confirmed |
| Reading the content is cheap | Hashing 500 MB took 0.17 s on this Mac, from the disk cache | nuanced: slower with a cold disk |

## Open decisions

Decided by the human in HL-5: option (a) in both.

1. **What to compare in untracked files.** (a) Their content. (b) Size and modification
   time: no reading, but it misses an edit that keeps both, and runs again when a file is
   only touched.
   Lean: (a). It is the same rule as for tracked files.
2. **Also fix the crash when the output cannot write a file name** (`TECH-DEBT.md`,
   "Spec 0004"; the check exits 1 but loses its message). (a) Yes, in this version.
   (b) Leave it as debt.
   Lean: (a). It is a small change in the same file, and saves another version.

Consequence of 1(a): if the check itself writes an untracked, not ignored file whose
content changes on each run (a report with a date), the hook runs it every turn. That costs
time and never hides a failure; ignoring the file in Git avoids it.

## Acceptance checks

In `tooling/test_check.py`, through the command and the Stop hook, written first; the
ones for the new behaviour are committed as expected failures:

- an untracked test passes, then is edited to fail with the same length, also with spaces
  and non-ASCII letters in its name: the hook blocks;
- the same when the earlier pass came from the command run by hand;
- untracked files that do not change, a broken link among them: the check runs once, not
  on every turn;
- a change in ignored files does not cause a run;
- an output that cannot write the file name: the message and `CHECK FAIL` still appear.
