---
size: M
status: APPROVED (HL-50)
---

# 0015 — An update merges the project's `.claude/config.md` instead of stopping

## Problem

`.claude/config.md` holds Cato's rules and the project's own values. When both sides change it, `update.sh --update` stops and the human
merges it by hand. Since 0.9.0 (spec 0014) every project ends up with its own "Critical areas", so every later version of Cato that
touches that file stops in every project.

## Goal

A project that filled in its critical areas, or tuned a number, gets Cato's changes to that file without work by hand, and loses nothing of
its own. If both changed the same lines, the update still stops and writes nothing.

## Scope

In: `tooling/project_update.py`, its tests, `docs/ADOPT.md`, `tooling/README.md`, `CHANGELOG.md`.
Out: any file under `.claude/`, `setup.sh` and `--adopt` (they already leave the project's values alone), `CLAUDE.md`, a release, and any
operation on a real project: only on copies.

## Premises

| Claim | What the code or data shows | |
|---|---|---|
| Updates conflict with the project's critical areas | `project_update.py`, `Plan.compare`: changed on both sides is a STOP. `CHANGELOG.md`, 0.7.6 and 0.9.0, tell the human to merge by hand | confirmed |
| Projects customise the file in many ways | The five projects compared with their version on 2026-12-31: four differ, all four only in the "Critical areas" list; the fifth is identical. No number is tuned | false |
| The values must move to a file of their own | `git merge-file` with the lists of those four projects, from 0.7.4, 0.8.0 and 0.9.0 to 0.9.0: 12 of 12 without conflict, and the result differs from Cato's only in the list | false |
| Adoption refuses a project with its own critical areas | `project_status.py`, `compare`: a shared file that differs is not something to decide | false |
| The manifest must change | It holds hashes of framework files only; `config.md` is listed as shared, without one | false |

## Open decisions

- **D1. How to separate Cato's text from the project's values.** (a) The update does a three-way merge of `config.md` with `git merge-file`: no
  new file, no migration, no new instruction, and it works from any adopted version. (b) A new project-owned file,
  `.claude/critical-areas.md`: clearer ownership, but a migration in every project, one more file for the agents to read, and tuned numbers
  would still conflict. Lean: (a).
- **D2. Which files are merged.** (a) Only `.claude/config.md`, the one that the project is expected to edit. (b) Every file that both
  changed; a rule edited on both sides could then mix without anybody reading it. Lean: (a).

Decided by the human in HL-50: D1 (a) and D2 (a).

## Acceptance checks

`tooling/test_project_update.py`, all through `update.sh` on synthetic projects. The first three fail before the change (expected failures until built):

1. A project with its own critical areas and a tuned number gets Cato's new section, keeps both values, and the preview says that the file is merged.
2. The same update run twice changes nothing the second time, and one interrupted after writing `config.md` is finished by running it again.
3. A project whose human already merged the file by hand needs no `--keep`.
4. If both changed the same line, the update stops and writes nothing (passes today; must keep passing). `--keep` still leaves the file as it is.

Also, not in the suite: the real update on clones of the five projects, from the version that each one has. The clones are discarded.
