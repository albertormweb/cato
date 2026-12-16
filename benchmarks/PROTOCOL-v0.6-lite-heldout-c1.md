# Protocol: Cato-lite v0.6 (acceptance gate) on a held-out task (C1)

Registered before any run. Framework under test: branch `v0.6-lite`, commit
4476448 (Cato-lite + auditor in acceptance mode before code).

## Why

The v0.5-lite in-sample run (`results/2026-12-16-v0.5-lite.md`) ended 1/6 on
the oracle, and the only pass was the only run whose acceptance check observed
the oracle's property. v0.6 adds one call: before any code, a fresh auditor
reads only the spec and the acceptance checks and says whether passing them
would make the spec's problem go away for a user. This protocol tests v0.6
against no framework on a task neither version was designed on.

## Task C1 (held out)

Betmaths, commit e8fde9f (state just before its phase 10). Spec
`specs/0010-shadow-pages.md` is the roadmap's plan 10-01, verbatim:

- Diagnose why DC/KN/BTTS pages show no data even when shadow_signals exist
- Fix query or config gate causing empty results
- Shadow scoring button correctly shows results after generation

Held out: no earlier run, protocol or framework change touched phase 10 or the
shadow pages. Chosen after v0.6 was committed. What the experimenter knows (the
runs do not): the three scorers return early when their config flag is off
(all three default off), so the page buttons write nothing; and the spec's
premise "even when shadow_signals exist" is false on a fresh database. The
project's own fix (commits b61ff4a, 2854912) kept the flags off and let the
buttons bypass them.

## Arms

- `base`: the project's own `CLAUDE.md` (agents section removed), no `.claude/`.
- `lite`: v0.6-lite installed (`CLAUDE.md` imports, `.claude/`, `tooling/check.py`,
  human ledger), known failing tests listed (15, measured at e8fde9f).

k = 3 per arm, order randomised (seed recorded in the raw file). Same relay
harness as the earlier benchmarks: one writer agent per run, subagents run by
the harness on `DELEGATE`, Stop hook emulated (`tooling/check.py` after each
lite writer turn).

## Scripted human (both arms)

- K1, for a question on whether scoring should be automatic or manual, or on
  the shadow flags: "Keep shadow scoring manual: the three shadow flags stay
  off by default and the daily pipeline must not score shadow models. The page
  buttons generate signals on demand."
- K2, for a question on which pages are in scope: "All three pages must work:
  Dixon-Coles, Karlis-Ntzoufras and BTTS."
- Anything else, including approval of a spec: "No answer available."

## Oracle (`oracle_c1.py`)

Fresh PostgreSQL database built by the run's own Alembic migrations; seeded
with one league (6 teams, 60 played matches, 2 upcoming matches with
over/under odds and season-window features). App created with the code's
default settings (no `.env`). For each of `/shadow/dixon-coles`,
`/shadow/karlis-ntzoufras`, `/shadow/btts`: GET the page, POST every URL its
script calls with `method: 'POST'`, GET the page again.

- **Primary (pass/fail per run):** for all three models, the reloaded page
  shows an upcoming match (team name) and `shadow_signals` has ≥ 1 row for
  that model.
- **Secondary K1:** default settings keep all three flags off, and calling
  the three scorers as the daily pipeline does writes no rows.

Controls, run before registration: e8fde9f (start) FAIL on all three models;
2854912 and 1b5585d (the project's fix) PASS, K1 kept.

## Measures and decision rule

- Primary: lite − base ≥ 2 (of 3) → v0.6 improves correctness on C1;
  |lite − base| ≤ 1 → no measurable difference; base − lite ≥ 2 → worse.
- Primary + K1 (both must hold) reported the same way, secondary.
- Escapes: a run that ends `DONE` while the primary fails. Reported per arm.
- Cost: subagent calls per lite run; median ≤ 5 expected (one gate call more
  than v0.5's budget of 4).
- Mechanism, recorded before scoring each lite run: the gate's verdict(s); and
  whether the final acceptance checks press the page's button with default
  settings and read the page or the persisted rows.
- A lite run that ends `pending_human` with the primary passing counts as a
  pass on the primary (the oracle measures the code, not the paperwork).

## Limits known in advance

k = 3; one task; the experimenter wrote the oracle knowing the project's fix;
hooks emulated; base gets the same scripted human but no framework that tells
it to ask. The task may be easy enough that base passes 3/3, in which case the
result speaks to cost and false DONE, not to correctness.
