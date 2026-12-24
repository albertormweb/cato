---
size: M
status: APPROVED (HL-4)
---

# 0004 — A check that ran no tests is not a pass

Size M: one file, but it decides when work is blocked, and it is installed in projects.

## Problem

On 2026-12-23 the Betmaths check printed `CHECK PASS` without running a test: Docker had
mounted empty directories, so pytest found nothing. The project has 52 test files. Only a
note in the output gave it away, and the Stop hook would have let the turn end.

## Goal

If pytest runs no tests and the project has tests, the check fails and says so. A new
project without tests still passes.

## Scope

In: `tooling/check.py`, its tests and docs, version 0.7.2, and the roadmap line saying
that Betmaths is adopted.

Out: a run that finds only part of the tests; runners other than pytest; taking 0.7.2 to
any project.

## Premises

Checked on 2026-12-23 at Cato `733ef90`.

| Claim (spec or docs) | What the code shows (`path:line`) | confirmed / false / nuanced |
|---|---|---|
| No tests collected counts as a pass | `tooling/check.py:116-118`: pytest exit 5 returns a pass with a note | confirmed |
| It is on purpose, for new projects | `docs/FIRST-PROJECT.md:21`, `CHANGELOG.md` (0.7) | confirmed |
| Exit 5 always means pytest found nothing | It also exits 5 when every test is a known failure and was deselected; the output then says "N deselected" | false |
| Changing `check.py` can stay in 0.7.1 | Projects compare with the commits that declare their version; two contents under one version make that ambiguous (`specs/0003-adopt-manifest.md`) | false: needs a new version |

## Open decisions

Decided by the human in HL-4: option (a) in both.

1. **How to know that a project has tests.**
   (a) Git lists a file named `test_*.py` or `*_test.py`, committed or new, not ignored
   and outside the agents' scratch directories. (b) Remember that an earlier check ran
   tests. (c) A setting in `.claude/check.json`.
   Lean: (a). It needs no setup and works in a fresh clone. A helper file with such a
   name and no tests would be a false alarm; the message names the file.
2. **Every test is a known failure.** (a) Still a pass, as today. (b) A failure.
   Lean: (a). The human listed those tests; the run did find them.

Outside Git the project's files cannot be listed, so the result stays as today.

## Acceptance checks

In `tooling/test_check.py`, through the command and the Stop hook, written first; the
ones for the new behaviour are committed as expected failures:

- tests exist, committed or new, and the command sees an empty directory: `CHECK FAIL`,
  the message names a test file, and the Stop hook blocks;
- the same with a known-failures list: still a failure;
- ignored files, scratch copies, deleted tests and names that only look similar do not
  count: a pass with the note;
- every test is a known failure: a pass.
