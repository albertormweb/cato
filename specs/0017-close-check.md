---
size: M
status: APPROVED (HL-51)
---

# 0017 — A command says whether a task can be closed

## Problem

"Done" is a list in `flow.md`, section 5, that the writer checks by reading. Nothing compares it with the record. In the logs of the six
repositories, on 2026-12-31:

- In 17 of 81 tasks, files other than documents differ between the last commit the `reviewer` saw and the last one the `auditor` saw. Most are
  tests or deployment scripts; a few touch the application, some perhaps from a merge of the main branch.
- Three tasks look unapproved in their logs. All three had a human decision or a later approval, but only prose says so.
- Some reports are under headings that `stats.py` does not read (`reviewer (ensayo)`), so they are not counted, without a warning.
- After the `auditor` approves, nothing looks at what is corrected afterwards.
- With no command in `check.json` the check exits 0 and prints no verdict. Cato's own repository is like that: its Stop hook never ran its tests.

## Goal

`python tooling/check.py --close <NNNN>` says, from the spec, the log, the human ledger and Git, whether the task can be closed and what is
missing. The statistics say what they could not read.

## Scope

In: `tooling/check.py`, `tooling/stats.py`, their tests, `.claude/flow.md` (section 5: run it, and where the acceptance of a REJECT is
written), `.claude/check.json` of this repository only (its own tests; `setup.sh` writes another one in each project), documents.
Out: new agents or files in projects, judging whether a report is right, blocking a merge, rewriting old logs.

## What it checks

1. The project check passes now, on a tree with nothing to commit.
2. The last `reviewer` report of the spec is a complete PASS (agent, status, findings).
3. M and L: the last `auditor` report is a complete PASS and no `reviewer` FAIL comes after it, or the spec's `accepted: HL-<n>` cites an entry.
4. M and L: `status: APPROVED (HL-<n>)`. Every cited entry exists in an intact ledger: this folder's or, in a worktree, the main
   checkout's. The output says which one.
5. L: every report has `text-only=<n>` and `test-only=<n>`, and at least that many list items below it.
6. No file of the application changed after the last approved commit. Tests that did are listed as "not checked again".

It reads what was written: a wrong report that is well written passes.

## Premises

| Claim | What the code or data shows | |
|---|---|---|
| Tasks are being closed falsely | The three doubtful ones are explained in their records; no false "done" found | false: the gap is that nobody can tell without reading |
| Text-only and test-only counts are missing | Reports before 0.7.6 and 0.9.0 do not have them, as expected; one later L report in Radar Canarias lacks them | nuanced |
| A session in a worktree has its ledger there | In the app the hooks use `CLAUDE_PROJECT_DIR`, the main checkout, so its decisions are recorded there (seen while writing this spec); in others they are in the worktree | nuanced |
| A turn that ends is a task that is done | The Stop hook does not know about tasks (`check.py`, `hook`) | false |

## Open decisions

- **D1. Where.** (a) An option of `check.py`, which every project already has. (b) A new file, with changes in the installer and the
  inventory. Lean: (a).
- **D2. With no check command.** (a) It cannot be closed: every task adds at least one test, so there is a command to write. The normal run
  prints `CHECK NOT CONFIGURED` and still exits 0. (b) It can, with a notice. Lean: (a).
- **D3. Changes after the last approval.** (a) The application: it goes back to the `reviewer`. Tests: listed, they do not block. Documents:
  ignored. (b) Any change blocks. Lean: (a), which is what `config.md` already says for L.
- **D4. Is it mandatory.** (a) `flow.md` asks to run it before saying "done". (b) A hook enforces it, but no hook knows which task a turn
  belongs to. Lean: (a).
- **D5. Cato's own check command.** (a) Its test suite, so that Cato is held to its own rule; about 2 to 4 minutes at the end of a turn that
  changed something, and a worktree needs a link to `.venv`. (b) None, and the suite is run by hand. Lean: (a).

Decided by the human in HL-51: (a) in the five.

## Acceptance checks

`tooling/test_check.py`, through the command, on an invented project with a real log, ledger and commits: a complete task closes with exit 0;
each of the six conditions, broken alone, gives exit 1 and names it. `tooling/test_stats.py`: a report under an unreadable heading is announced.

Also: the command on the closed tasks of the six repositories, read only, to look for false alarms.
