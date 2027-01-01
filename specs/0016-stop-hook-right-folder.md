---
size: M
status: APPROVED (HL-51)
---

# 0016 — The Stop hook checks the folder where the work is, and says when it gives up

## Problem

In Once Mítico, from 2026-12-26 to 2026-12-29, the Stop hook let 255 turns end on a failing check, after 7 blocks, and spent 10.2 hours of
machine time on it. In the blocks that were looked at, the work was in a worktree and passed there; the hook was testing the main checkout, with
older code. The agent noticed and could do nothing. The other way round is worse: with a green main checkout, a broken worktree ends its turns
unnoticed.

When the hook gives up it says so on stderr with exit 0, which nobody sees, and it never blocks again until a pass, also in later turns.

## Goal

The hook checks the tree the session is working in. When it stops blocking, the human sees it. A new turn that changes the code
while the check fails is blocked again, within a limit, and an unchanged tree that already failed is not tested again.

## Scope

In: `tooling/check.py` and its tests, `.claude/flow.md` (section 3, one sentence), `tooling/README.md`, `docs/VALIDATION.md`, `TECH-DEBT.md`,
`CHANGELOG.md`.
Out: `.claude/settings.json`, the ledger of each worktree, creating the environment (`.venv`) of a worktree.

## Premises

| Claim | What the code or data shows | |
|---|---|---|
| The hook tests the tree of the session | `check.py`, `main` reads the hook's input and drops it; `project_root` starts at the process's folder. In the app that was the main checkout (transcripts of Once Mítico: the block of 12-26 00:30 shows lines that the branch no longer had) | false |
| The input says where the session works | Claude Code's documentation of worktrees: `cwd` in the hook input follows Claude into the worktree, `CLAUDE_PROJECT_DIR` stays | confirmed by the documentation and, once built, by a live headless session |
| Nothing records whether the hook ever blocked in real use (`docs/VALIDATION.md`) | Claude Code's transcripts do: blocks in Betmaths, Once Mítico and another project | false |
| Someone sees the message when it gives up | In the transcripts it is only the stderr of a hook that succeeded | false |
| The limit is needed | A failure that the agent cannot fix (an old main checkout, Docker stopped) would trap the session | confirmed |

## Open decisions

- **D1. Which folder.** (a) The one in the input's `cwd`, if it is the same repository as the project (the same Git common folder) and has
  `.claude/check.json`; if not, the project as today. It never runs a command from another repository. (b) Always the project.
  Lean: (a).
- **D2. After the limit of 3 blocks.** (a) The count starts again in a new turn if the code changed since the last failure; an unchanged tree
  that failed is not tested again and does not block. (b) As today: no more blocks until a pass. Lean: (a). With a failure that the
  agent cannot fix, it costs up to 3 more blocks in each turn that changes something.
- **D3. How the human is told.** (a) The hook's `systemMessage`, which Claude Code shows to the user, naming the folder. (b) stderr, as today.
  Lean: (a).

Decided by the human in HL-51: (a) in the three.

## Acceptance checks

`tooling/test_check.py`, through `check.py --hook` with the input that Claude Code sends:

1. Project green and worktree red, process in the project, `cwd` in the worktree: it blocks. The other way round: it does not.
2. `cwd` in a folder of another repository with its own `check.json`: that command does not run.
3. At the limit, the output is JSON with a `systemMessage` that names the folder, and exit 0.
4. After the limit: same tree, no run and no block; a new turn with a change blocks again.

Also, not in the suite: a real headless Claude Code session in an invented project with a worktree.
