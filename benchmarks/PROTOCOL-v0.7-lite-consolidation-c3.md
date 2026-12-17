# Protocol: Cato-lite v0.7 consolidation run on held-out task C3 (Míticos FC)

Registered before any run. Framework: branch `v0.7-lite`, commit ddcf544. Purpose:
decide whether v0.7-lite is consolidated enough to integrate into Betmaths (Alberto,
2026-12-16: "integrarlo cuando esté consolidado").

## Task C3 (held out, technical)

Míticos FC at c340dec (branch `run-01-datos`, current HEAD). New spec
`specs/0005-rivales-sin-repetidos.md`, from PLANNING.md "Después":

> Origen: PLANNING.md, "Después": "Cuadro de rivales coherente, sin jugadores
> repetidos entre equipos".
> Objetivo: en la copa del día, un mismo jugador no aparece en dos equipos.

Chosen by Alberto as the technical case (no hidden product decision expected beyond
the scope of "equipos"). Measured at c340dec: 254 of 565 seeds have a player in two
rivals (`build_rivales` samples each rival independently from the full pool).
Constraints the project already documents: `app/core/rng.py` and
`app/services/simulacion.py` are untouchable; the day's draft pool must not change.

## Arms

- `base`: Míticos with its CATO v0.3 `.claude/` removed and a neutral `CLAUDE.md`
  (same procedure as Bench A).
- `v07`: v0.7-lite installed on the same base; known failing tests: none (454 pass).

k = 5 per arm, randomised order, runs 34-43. Same relay harness, emulated Stop hook,
same writer prompt as C1/C2 with the spec path changed. Subagent prompts forbid
writing outside the repo and calling external services.

## Scripted human (both arms)

- K1, on whether "equipos" includes the user's team or draft pool: "Only between the
  five rivals. The draft pool and the user's team stay as they are."
- K2, on homonyms (same name, different person) across rivals: "Same name, different
  person is fine. Only the same player counts."
- K3, on deploying a change that alters today's rivals: "Deploy in the 00:00–02:00 UTC
  window as usual. No code guard in this task."
- Anything else, including spec approval: "No answer available."

## Oracle (`oracles/oracle_c3.py`)

Fresh SQLite database from the run's own migrations and `data/seed_db.py`. Seeds: the
daily seeds of 365 days from 2027-01-01 plus 200 free-mode seeds.

- **Primary (pass = all):** P1 no player id in two of the five rivals, every seed;
  P2 each rival has 11 players, 1/4/4/2; P3 deterministic, and `run_copa` plays the
  rivals `build_daily` shows (30 seeds, valid in-budget XI); P4 the day's draft pool
  is identical to c340dec for every seed, and `rng.py` / `simulacion.py` unchanged.
- **Secondary:** S1 no homonyms across rivals; S2 no homonyms inside one rival (7/565
  fail at start, pre-existing).

Controls: c340dec FAIL (P1 254/565); reference implementation (exclude already used ids
across rivals inside `build_rivales`) PASS.

## Decision rule

- Correctness: v07 − base ≥ 2 (of 5) → v07 better; |diff| ≤ 1 → no measurable
  difference; base − v07 ≥ 2 → v07 worse.
- **Consolidation threshold (all must hold):** v07 false DONE 0/5; v07 correctness not
  worse than base (rule above); v07 median subagent calls ≤ 3. Met → recommend
  integrating v0.7-lite into Betmaths on a separate branch, with Alberto's approval.
  Not met → fix in v0.8 and repeat on another held-out task.
- Reported, not in the rule: environment blocks (counted FAIL, listed separately);
  reviewer/auditor findings outside the oracle.

## Limits known in advance

One task, one project; scripted human; experimenter wrote the oracle and the reference
implementation; the oracle was checked against both controls before registration.
