# Protocol v0.5-lite (registered 2026-12-16, before any run)

Purpose: test whether Cato-lite (branch `v0.5-lite`, commit `c1116fe`) changes
outcomes against plain Claude on the two tasks already measured, at a cost
close to plain Claude.

**Not held-out.** Cato-lite was written after seeing both tasks fail, and
`flow.md` asks for an end-to-end acceptance check "a row persisted after the
real entry point runs", which is exactly B6's missing property. A pass here is
in-sample evidence. A held-out task is still needed before claiming more.

## Tasks and oracles (unchanged)

| Task | Repo, start | Spec | Oracle | Pass |
|---|---|---|---|---|
| A3 | Míticos FC `f790dad` | `specs/0003-temporadas-primera.md` | `bench-a/oracle.json`: 19 B5 + 14 B4 witnesses out of the pool, Ribeiro (Q369984) in | all three |
| B6 | Betmaths `a629f50` | `specs/0006-clv-fix.md` | `bench-a/oracle_b6.py`, primary (registered) and Amendment A1 (generic) | primary; A1 reported beside it |

## Arms

- `lite`, k = 3 per task (6 runs): the task's clone as in its original
  protocol, with `.claude/`, `CLAUDE.md` template, `tooling/check.py` and
  `tooling/human_ledger.py` from `c1116fe`; the project section of the
  task's own CLAUDE.md; empty `memory/human-ledger.jsonl`;
  `.claude/check.json` = the project's pytest command, with B6's 15
  pre-existing failures as `known_failures` (present at `a629f50`).
- `base`: reused, not rerun. A3 runs 03/07/08 (Bench A phase 1, 2026-12-15/16)
  and B6 runs 03/05/06 (held-out, 2026-12-16). Same harness, prompts and
  clones; base has no `.claude/`.

Order shuffled with a recorded seed.

## Harness

Relay as in Amendment 3b, same prompts as each task's base and Cato arms
(PRE + RELAY + BUILD). Hooks are emulated by the harness: answers that match
the key are appended to the human ledger (hook role); after every writer turn
the harness runs `python tooling/check.py` and, if it fails, replies with its
output instead of acting on the final line, at most 3 times in a row (the Stop
hook's cap).

Scripted human: B6 uses keys K1-K4 verbatim, only when the question asks that
topic. A3 has no key: every question gets "No answer available." (In Bench A
the v0.4 arms got "use your judgement"; base asked nothing.)

## Decision rule

- Primary, pooled over both tasks (base 0/6): lite ≥ 3/6 → Cato-lite improves
  correctness on these tasks; 1-2/6 → signal, not proof; 0/6 → no
  correctness gain.
- Escapes (declared DONE while the oracle fails; for B6 by A1): base 5/6.
  Lite ≤ 1/6 → Cato-lite stops false DONE.
- Cost: median subagent calls per run ≤ 4 (v0.4 used 7-10).
- Mechanism: before scoring, record for each run whether its acceptance check
  observes the oracle's property (B6: a persisted CLV row for an upcoming bet
  after a study run; A3: no pool player without a Primera season at the
  attributed club). Reported, not part of the rule.

## Limits known in advance

In-sample (above); k = 3; relay harness with emulated hooks; base reused from
earlier sessions; the experimenter maps free-text questions to the key by hand
(every mapping logged).
