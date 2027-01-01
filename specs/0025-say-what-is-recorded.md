---
size: M
status: APPROVED (HL-68)
---

# 0025 — Say what the ledger records before people commit it

## Problem

The final audit of 0.13.1 to 0.13.3 rejected them for this: the ledger of decisions saves whole messages of the human and the path of their home
folder, and every guide says to commit everything without a word about it. It was already so in 0.13.0. The audit also left known small errors
in the documents and in a question of `setup.sh`.

## Goal

Somebody who installs Cato knows, before the first commit, what it saves of what they write and how to keep it out of Git. The documents that are going to be
published have no error that we already know.

## Scope

In: `README.md`, `docs/FIRST-PROJECT.md`, `docs/ADOPT.md`, `docs/VALIDATION.md`, `docs/EVIDENCE.md`, `pilot/README.md`, `tooling/README.md`, the cost report of spec 0023, the
example in the question of `setup.sh`, and their tests. It goes in 0.13.3, which is not published.

Out: what the ledger records, `.claude/`, and `.gitignore` by default in `setup.sh`.

## Premises

| Claim | What the code shows | |
|---|---|---|
| The ledger saves whole messages | `tooling/human_ledger.py:238-250`: the whole text of a message that has a word such as "approve", "accept" or "reject", and `transcript_path` | confirmed |
| It also saves the answers | `tooling/human_ledger.py:257`: every question of the agent, with its answer | confirmed |
| A new project commits it | `setup.sh` creates it, and no line of `.gitignore` covers it | confirmed |
| Cato works with the ledger out of Git | Cato's own is not tracked, and `check.py --close` finds it, also from a worktree | confirmed |

## Open decisions

Decided by the human in HL-68: a warning in the guides, not a change in what is recorded; and one tag, `v0.13.3`, when publishing is approved.

## Acceptance checks

In `tooling/test_documents.py`:

- The README, both installation guides and the one of the pilot name the file, say that it saves messages, and say so before the step that commits or that
  invites to use a project of one's own.
- In an invented project installed with `setup.sh`, the commands of `docs/FIRST-PROJECT.md`, as written, leave the ledger out of the commit, and also take it
  out of a project that had already committed it, without deleting it.
