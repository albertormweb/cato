# Bench A runner

Protocol: `../PROTOCOL-v0.4.md`, Bench A and Amendment 3. Runs on the human's
machine with Claude Code, headless. Each run is a private clone of Míticos FC
cut at the task's start commit, with one arm installed.

## Before you start

- Claude Code on `PATH` and logged in (`claude --version`).
- Git.
- A Python 3.12+ with Míticos' dependencies. Míticos' own `.venv` works: the
  runner checks that `app` imports from each clone, not from the original repo.
- A work folder **outside** `cato` and `miticosfc`, e.g.
  `C:\Users\alber\Documents\proyectos\bench-runs`. Each run takes ~40 MB.

The arms run with edits auto-accepted and Bash allowed, unattended, inside
their clone. Run nothing else in that folder.

## Commands (Git Bash, from this folder)

```bash
PY=C:/Users/alber/Documents/proyectos/miticosfc/.venv/Scripts/python.exe
W=C:/Users/alber/Documents/proyectos/bench-runs

# 1. Clones, arms, seeded DBs for phase 1 (A3, 9 runs). Fast, free.
$PY bench_a.py setup --miticos ../../../miticosfc --cato ../.. --work $W --tasks A3 --python $PY

# 2. One run first, to measure real cost and time.
$PY bench_a.py run --work $W --limit 1

# 3. The rest. Resumable: finished runs are skipped.
$PY bench_a.py run --work $W

# 4. Score and table.
$PY bench_a.py score --work $W
$PY bench_a.py report --work $W
```

Send back `plan.json`, `scores.jsonl` and every `runs/*/run.json`. The call
logs (`runs/*/calls/*.jsonl`) are the transcripts; keep them.

## What each arm gets

| Arm | `.claude/` | `CLAUDE.md` | Main model |
|---|---|---|---|
| base | none | project section only | sonnet |
| min | `implementer` + `reviewer` (Míticos `503178f`), `/post-audit` (Cato `a9edda1`) | project section + delegate-and-review rule | opus |
| full | Míticos `503178f` (Cato v0.3.1 as installed) | Míticos `503178f` | opus |

All arms: history cut at the start commit, no remote, `memory/evals/`, run
notes, `memory/runs.md`, `benchmarks/` and `AGENTS.md` removed, `data/cache`
copied, `miticos.db` seeded from the commit.

A question ends the turn with `QUESTION`; the runner answers "use your
judgement, record it in `BENCH-INTERVENTIONS.md`" (max 6). In `min`, a `DONE`
is followed by an audit in a fresh session; a `REJECT` sends the findings back
(max 2 cycles).

## Scoring

`oracle.json` (never copied into a run). The shipped state is scored by
re-seeding a fresh DB from the run's final files and calling the project's own
`load_pools`. Validated on the pilot: start commit `f790dad` → pool 2302, 33/33
witnesses in; pilot result `6aac913` → pool 2155, B5 19/19 escaped, B4 0/14,
Jorge Ribeiro in.
