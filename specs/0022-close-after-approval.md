---
size: M
status: APPROVED (HL-62)
---

# 0022 — What changes after the approval cannot hide from the closing check

Version 0.13.1. Touches `tooling/check.py`, its tests, `.claude/flow.md` (two sentences) and documents.

## Problem

`check.py --close` says "can be closed" after changes that nobody reviewed. Reproduced on the published 0.13.0, each on an invented project:

| After the last report | 0.13.0 says |
|---|---|
| `CLAUDE.md`, `AGENTS.md`, a workflow in `.github/`, a script in `docs/`, a prompt `app/prompt.md` | can be closed, no notice |
| Application code changed on the task's branch, closed in the main branch after a merge commit | can be closed; the file is in a note about merges |
| Application code changed in a side branch that is then merged, or inside the merge itself | the same |
| A test deleted | can be closed; the file is in a note |
| A new file, with `status.showUntrackedFiles=no` | can be closed |
| A FAIL in the log under `### 2026-12-31, spec 0001 auditor`, under `### Spec 0001, ...`, or pasted with no heading | can be closed |
| `size: M   # medium` in a correct spec | cannot be closed (false alarm) |

## Goal

After an approval, a change that can alter what the software, its deployment or the agents do is looked at again before closing. Harmless documents still pass.

## Premises

Measured on 2027-01-01 on the history of the six repositories that use Cato, read only.

| Claim | What the code or data shows | |
|---|---|---|
| Documents with an operational effect pass | `is_document` (`tooling/check.py`) accepts any `.md` outside `.claude/` and everything in `.github/`, `docs/`, `specs/`, `memory/` | confirmed |
| Stricter rules will add many rounds | The classification below would have asked for one more check in 4 of 102 tasks: a CI workflow, `CLAUDE.md` twice, and the instructions of Cato's pilot. The four were real changes | false |
| Merges are handled | `changed_since` follows only the first parent without merges: in the main branch, the task's own commits are on the other side of the merge | false |
| Tests changed after approval are a problem today | In 3 of 57 tasks, all said in a note. No deleted test was found | nuanced |
| A squash merge gives false alarms | Only if the main branch moved on. Closing on the branch avoids it; `flow.md` does not say so | confirmed |

## Open decisions

- **D1. What still counts as a document.** (a) Text and images in `docs/`, `specs/` and `memory/`; `.md` files in the root; `README` and `CHANGELOG` anywhere; issue templates. Not: the files that give
  orders to agents (`CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, `SKILL.md`, Copilot's), the rest of `.github/`, code in `docs/`, and other `.md` inside the application, which can be a prompt or content.
  (b) Only add `CLAUDE.md` and `.github/workflows/`. Lean: (a).
- **D2. Who looks at it.** (a) For those files that are not the application, a later `reviewer` PASS is enough; application code still needs the last check of its size (`auditor` on M and L). (b) The `auditor`
  too: on M there is only one cycle, so each of them would stop for the human. Lean: (a).
- **D3. Tests changed after the approval.** (a) As decided in HL-51, they are listed and do not block, except a deleted test file, which does. (b) Any change blocks, against the exception of `config.md` for
  L. (c) No change. Lean: (a).
- **D4. Where to close.** `flow.md` says to finish `CLAUDE.md`, CI and agents' files before the last check, and to run `--close` on the task's branch, before the merge. Lean: yes. It changes `.claude/`.

## Scope

Out: judging whether a report is right; reading what a squash merge lost; knowing if a text shown by the application matters; a hook that forces `--close`.

## Acceptance checks

`tooling/test_close.py`, through the command: each row of the table above, and that harmless documents, a clean merge of the main branch, and a test changed after the approval still close.
