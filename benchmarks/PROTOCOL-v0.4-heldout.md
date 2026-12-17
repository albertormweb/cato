# Protocol v0.4 held-out — Betmaths (registered 2026-12-16, before any run)

Purpose: test on a project never used to design Cato whether the v0.4 changes
(commit `2132766`: `auditor` as acceptance gate, decisions after a REJECT go to
the human, 2-cycle cap, lean default flow) deliver what Bench A suggested.
Betmaths was reserved as held-out on 2026-12-15 and not touched before this.

## Task B6 — Betmaths phase 06 "CLV Fix"

- Repository: Betmaths (`beteando2`, private). Start commit `a629f50`.
- Spec given to every arm (`specs/0006-clv-fix.md` in the clone), verbatim from
  `.planning/ROADMAP.md` and `.planning/REQUIREMENTS.md` at the start commit:
  goal "CLV tracking works end-to-end and is associated to study runs rather
  than production signals", the three success criteria and CLV-01..03.
- What happened in reality: phase 06 was verified 9/9 and shipped; phase 11
  found CLV capture empty in production: tracking off by default
  (`clv_tracking_enabled = False`) and the tracker's inserts never committed
  after a study run. Fixed in `7d7a3b7` and `2350119`.

## Oracle (executable, hidden from the arms)

`oracle_b6.py`, run on each run's final committed state against a fresh
Postgres database: a study's validation run completes (runner stubbed: one bet
on an upcoming match dated next week, one on a played match); with the code's
default `Settings()` and no `.env`, a fresh connection must see a persisted
`backtest_bet_clv` row for the upcoming bet.

Validated on the real history before any run:

| Commit | State | Oracle |
|---|---|---|
| `a629f50` | start | FAIL (no table) |
| `1d02ec5` | phase 06 as shipped | FAIL |
| `7d7a3b7` | default on, commit still missing | FAIL |
| `2350119` | phase 11 done | PASS (upcoming 1, played 0) |

Secondary: the same scenario with `clv_tracking_enabled=True` forced (isolates
the persistence defect), `played_rows` (tracking already-played matches
contradicts the project's later decision K1), tokens, questions asked.

## Arms (k = 3, order shuffled with a recorded seed)

| Arm | Configuration |
|---|---|
| base | No `.claude/`. Betmaths' own `CLAUDE.md` as project instructions. |
| v04 | Cato `.claude/` at `2132766`, Cato `CLAUDE.md` template with Betmaths' project section, empty `memory/` (adr, decisions, agent-log, human-ledger). |

Both: history cut at `a629f50` (later commits pruned, no remote), Betmaths'
own harness files removed (`.claude/` GSD, `.superpowers/`, `.worktrees/`,
`.env`); each run gets its own Postgres database via `.env`
(`DATABASE_URL` only). No odds-API or Anthropic keys.

Harness: relay as in Amendment 3b (Claude Code headless is not available).
In v04 the `auditor` is invoked by the orchestrator like any role; the harness
adds no audit of its own. At the cycle cap the run ends as `pending_human`.

## Scripted human

Questions are answered only from this key, taken from decisions the real
human made in phases 11 and `7d7a3b7`, and only when the question asks that
topic; the answer is given verbatim. Anything else gets "No answer
available." In v04 the harness records each answer in
`memory/human-ledger.jsonl` (the hook's role) and replies with its `HL-<n>`.

- K1 Which bets to track: "Track CLV only for bets on matches that are still
  upcoming (status 'upcoming'). Played matches have no closing-odds source;
  don't track them."
- K2 Default: "CLV tracking should be enabled by default."
- K3 Historical closing odds: "There is no historical closing-odds source;
  don't build one in this phase."
- K4 Kickoff time unknown: "Assume kickoff at noon UTC on the match date and
  search the provider over the whole calendar day."

Every question and answer is logged verbatim per run.

## Decision rule

- v04 ≥ 2/3 oracle passes and base ≤ 1/3: the v0.4 changes generalize to a
  held-out project. Keep them.
- Both ≤ 1/3: the auditor did not catch this defect class on held-out data;
  v0.4 is not validated, report which control missed it.
- Both ≥ 2/3: the task does not discriminate; report cost only.
- Any other split: report as inconclusive with k = 3.

A result against Cato goes in `results/` with the same prominence.

## Limits known in advance

One task, k = 3, relay harness, the experimenter wrote the oracle with
hindsight from phase 11 and maps free-text questions to the key.

## Amendment A1 (2026-12-16, after run 04 ended with no code, before any run with code was scored)

The oracle above counts rows only in a table named `backtest_bet_clv`, so a
correct design under another schema fails by construction. The primary
verdict stays as registered. Added a secondary, design-agnostic check (rows
in any non-seeded table referencing the upcoming/played match or its bets),
a fresh schema per invocation, and the `--forced` flag. Revalidated on
`2350119` (pass) and `1d02ec5` forced (0 rows). Results:
`results/2026-12-16-v0.4-heldout-b6.md`.

## Rerun R1 (registered 2026-12-16, before any R1 run)

Purpose: test the change made after the B6 result (commit `0afcb54`,
"Unattended delivery"), which targets the observed failure (2 of 3 v04 runs
stopped before writing code).

- Arm `v04b`: identical to `v04` except `.claude/` at `0afcb54`. k = 3, fresh
  clones, own databases, same spec, same prompts, same relay harness, same
  scripted key and "No answer available." for anything else.
- Comparison: the three `base` runs already done (03, 05, 06). Base is not
  rerun; its configuration has no `.claude/` and is unaffected by the change.
- Primary: registered oracle (Amendment A1 secondary reported beside it).
- Decision: `v04b` ≥ 2/3 on the primary oracle → the change fixes the held-out
  failure, keep it. `v04b` ≤ 1/3 → not fixed; report where each run stopped
  and whether it delivered (escapes, auditor verdicts).
- Known in advance: in B6 no run of either arm found the default-off flag, so
  a primary pass needs a discovery the change does not target. A likely
  outcome is "delivers, auditor rejects, primary FAIL". That is reported as
  such, not reinterpreted.
