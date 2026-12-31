---
size: M
status: APPROVED (HL-45, HL-46)
---

# 0014 — Security: ask once what is delicate, and never attack to check

## Problem

"Critical areas" decides which tasks get the full check, and it is easy to forget: it still says `<none yet>` in two of the three projects that
use Cato. And nothing tells the `reviewer` and the `auditor` how far they may go to confirm a security failure, or what to do with one that
they cannot confirm.

The first version of this spec, approved in HL-45, also had a checklist of 14 kinds of failure. It was dropped by the human in HL-46: in the first half of
its trial, three reviewers with today's rules found the 8 planted failures without it
(`benchmarks/results/2026-12-31-security-checklist.md`).

## Goal

In a project with Cato, the human is asked once what is delicate. A security failure is confirmed without attacking anything, and a serious one
that cannot be confirmed is not lost.

## Scope

In: `.claude/config.md` (a short section "Security findings"), one instruction in `reviewer.md` and one in `auditor.md`, one sentence in `flow.md`
(section 2), `AGENTS.md` and its copies, documents, `CHANGELOG.md`, `benchmarks/security/`.
Out: the checklist, new agents, `rules-hard.md`, new dependencies or scanners, a review of any project, a release of Cato.

## Premises

| Claim | What the code shows | |
|---|---|---|
| The checkers need a list to find the usual failures | `benchmarks/results/2026-12-31-security-checklist.md`: 8 of 8 in three runs without it | false for well-known failures in a small diff; not known for subtler ones |
| `.claude/config.md` in Cato is only Cato's | `setup.sh` copies it to each project | false: Cato's own must stay `<none yet>` |
| The checkers may not run code against a real system | `rules-hard.md` forbids production calls without approval; nothing forbids testing an attack on another system | nuanced |
| The human is asked for the critical areas | Only `docs/FIRST-PROJECT.md` mentions them | false |
| Writing the answer in `.claude/config.md` needs approval | `rules-hard.md`: "Modifying anything inside `.claude/`" | confirmed: the human's answer is that approval |

## Open decisions

- **D1. When the list is read.** Without effect: there is no list.
- **D2. How a failure may be confirmed.** (a) By reading, and with an ordinary test on the project's own local copy with invented data, for example asking as
  user A for something of user B; never on a real site, a shared environment or someone else's system. (b) By reading only.
- **D3. A high or medium failure that cannot be confirmed that way.** (a) It is marked "unconfirmed, needs a manual test" and blocks until the code is corrected or
  the human accepts it in the ledger. (b) It is listed and does not block.
- **D4. Who fills in the critical areas.** (a) On the first M or L task with `<none yet>`, the agent proposes a list from the code and asks once; "none" is a valid
  answer and is written. (b) Only a notice in the documents.

Decided by the human: D2 (a) and D3 (a) in HL-45; D4 (a), part of the proposal approved in HL-45 and named again in HL-46; no checklist, in HL-46.

## Acceptance checks

1. `tooling/test_security_rules.py`: a project created with the real `setup.sh` has the three rules, and its own critical areas are still empty. Expected
   failure until built.
2. `benchmarks/security/PROTOCOL.md`, second part: agents that apply the rules, in a project and on written situations.
