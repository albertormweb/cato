# Benchmarks

How Cato is measured against plain Claude Code. Protocols and oracles are registered before the
runs; results are in `results/`. What they show together, and what they do not:
`docs/VALIDATION.md`.

| Protocol | Question | Result |
|---|---|---|
| `PROTOCOL-v0.4.md` | Which controls make delegation safe | `results/2026-12-15-*`, `results/2026-12-16-v0.4-bench-a3.md` |
| `PROTOCOL-v0.4-heldout.md` | The same, on held-out B6 | `results/2026-12-16-v0.4-heldout-b6.md`, `-r1.md` |
| `PROTOCOL-v0.5-lite.md` | Whether the reduced version keeps the outcomes | `results/2026-12-16-v0.5-lite.md` |
| `PROTOCOL-v0.6-lite-heldout-c1.md`, `PROTOCOL-v0.6-lite-ablation-c1.md`, only on branch `v0.6-lite` | A hidden product decision, held out (C1) | `results/2026-12-16-v0.6-lite-heldout-c1.md`, `-ablation-c1.md`, only on that branch |
| `PROTOCOL-v0.7-lite-heldout-c2.md` | A technical task, held out (C2) | `results/2026-12-16-v0.7-lite-heldout-c2.md` |
| `PROTOCOL-v0.7-lite-consolidation-c3.md` | Another project, k = 5 (C3) | `results/2026-12-17-v0.7-lite-consolidation-c3.md` |
| `text-only/PROTOCOL.md` | Whether a checker tells a text-only finding apart; no comparison with plain Claude Code | `results/2026-12-25-text-only-findings.md` |
| `text-only/LOG-PROTOCOL.md` | Whether auditors judge the list of those findings the same way | `results/2026-12-25-text-only-log.md` |

Two reports are not benchmarks but real use: `results/2026-12-17-betmaths-field.md` and
`results/2026-12-17-new-project-e2e.md`.

The protocols, oracles and results are evidence and keep their original wording. "Míticos" and
"Míticos FC" in them are the project now called Once Mítico. Oracles, such as
`tasks-miticos-v0.4.md`, must never be copied into an arm's worktree.

## What to measure

The honest comparison is the same real task, on the same real repository, with
and without Cato. Suggested metrics, in rough order of how much they matter:

| Metric | Why | How to capture |
|---|---|---|
| Correctness | A cheaper wrong answer is not an improvement | Task-specific acceptance tests, written before the run |
| Rework | Structure should reduce work thrown away | Lines added then deleted across the session |
| Over-building | The minimalism ladder's whole purpose | Diff size vs. a minimal reference solution |
| Token cost | Delegation adds overhead; does it pay for itself? | Provider usage reporting |
| Wall-clock time | Sequential agents are slower per task | Session duration |
| Human interventions | Fewer course-corrections is the real win | Count of times the human had to redirect |

Cato adds coordination overhead by design, so it should *lose* on raw token count
for trivial tasks and win on correctness and rework for non-trivial ones. If it
loses on both, the framework isn't earning its keep and should be simplified.

## Method

1. **Pick a real repository**, not a toy. Something with existing conventions the
   agent has to respect.
2. **Write acceptance tests first**, before either arm runs, so neither run can
   influence what counts as success.
3. **Define the task set**: at least 10 tickets spanning trivial, medium and
   large. Fewer than that and variance swamps the signal.
4. **Run both arms**: baseline (plain Claude Code, no Cato) and Cato, from the
   same starting commit, same model, same prompt text.
5. **Repeat.** n=1 tells you almost nothing. n=4 per task is a reasonable floor.
6. **Score the diff**, not the transcript. What landed in the repo is the outcome.

## Fairness traps

Worth naming, because they're easy to fall into and they inflate results:

- **Unfair baseline.** A bare model padding its answer with prose and options
  isn't a fair comparison for an agent doing real work. Compare agent to agent.
- **Cherry-picked tasks.** Tasks with an obvious over-building trap flatter the
  minimalism ladder. Include tasks where the correct solution is already minimal —
  the gain there should be near zero, and reporting that is what makes the rest
  credible.
- **Scoring what you optimised for.** If you only count lines of code, you'll
  reward deleting error handling. Correctness has to gate everything else.
- **Ignoring variance.** Report the spread, not just the mean.

## Reporting

Results go in `results/<YYYY-MM-DD>-<description>.md` and must include: model and
version, task list, n, both arms' raw numbers, the spread, and an explicit
limitations section. If a result is later shown to be unfair, correct the number
downward in place rather than quietly leaving it up.
