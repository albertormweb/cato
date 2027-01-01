---
size: M
status: APPROVED (HL-54)
---

# 0020 — Several projects from one command

## Problem

`update.sh` works on one project. To know which ones are behind, and to update them, the human or an agent repeats it for each one and reads
some 25 lines each time.

## Goal

One command says, in one line per project, which version of Cato it has and whether it is behind; and another previews or applies the same version to all
of them or to the chosen ones, each with its own result.

## Premises

Read on 2026-12-31, without writing in any project.

| Claim | What the code or the projects show | |
|---|---|---|
| Projects fall behind | Of five projects, three have 0.9.0 and two have 0.7.4, five releases earlier. Those two were never adopted (no manifest), seen while building: they need `--adopt` first | nuanced |
| Nothing says so today | `update.sh --status` compares a project with the version it already has: for the two old ones it says "0 - nothing to decide" | confirmed |
| Updating several needs new update code | `update.sh --update` already does each one all or nothing, with a pinned target, a preview and its undo (`tooling/project_update.py`) | false: it is enough to call it |
| The last commit is a good target for all | Without `--to`, the target is the last commit of this Cato, released or not (`find_target`) | false: for several projects, the last released version (its tag) |
| `update.sh` protects work in progress | It stops if the files that it writes have uncommitted changes; other changes stay mixed with the update | nuanced: with several projects nobody is looking at each one, so any uncommitted change skips that project |
| All of them are on their main branch | Two are on the branch of a feature, one on the branch of an update, and one has four more worktrees | false: the branch has to be shown before applying |

## Open decisions

- **D1. Where the list is.** (a) `~/.cato/projects.txt`, on this computer: one path per line, that can be edited by hand. (b) Inside Cato's repository, which
  is public: it would publish the names of private projects. (c) No list: the paths each time. Lean: (a).
- **D2. What applying does.** (a) What `update.sh` does today: it writes in the folder, on the branch that is there, and commits nothing; a project with
  uncommitted changes is skipped. (b) A branch and a commit in each project. Lean: (a): committing in somebody's project is their decision.
- **D3. What applying needs.** (a) `--to` with a version or a commit, and the names of the projects or `--all`. (b) Just `--apply`. Lean: (a).

## Scope

- New `tooling/projects.py`, only in Cato: `add`, `remove`, `status` and `update`. It calls `update.sh` for each project and does not know how to update.
- An error in a project does not stop the others. The summary has one line for each, and the exit code is not 0 if any failed or was skipped.
- After an interruption, the same command goes on: those already done say "up to date", or are skipped until their changes are committed.
- Out: finding projects by itself, updating from GitHub, running each project's check, committing, and an interface.

## Acceptance checks

`tooling/test_projects.py`, seven checks through the command, on an invented Cato and invented projects. Committed as expected failures.

After building it: on disposable clones of the five real projects. The real ones, only `status`, which does not write.
