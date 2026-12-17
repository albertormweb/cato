# Protocol v0.4 — which controls make delegation safe?

Status: **pre-registered, not yet run.** Written 2026-12-15, before any arm
executes. Changing a threshold or an oracle after the first run invalidates the
comparison; if that happens, say so in the results file.

This protocol replaces the open-ended "Cato vs plain Claude Code" plan in
`README.md` with a narrower question the Míticos FC pilot can actually answer.

## Why this experiment

The pilot (Míticos FC, runs 01–05, 2026-08-25 → 2026-10-04) produced three facts:

1. **Every run passed every internal control and every run shipped a material
   defect.** 5/5 runs: `qa_result: PASS`, `result: PASS`, post-audit
   `MATERIAL_DEFECT`.
2. **The reviewer was the only role that caught defects reliably.** It is
   credited with 20 of the 24 findings recorded in `runs.jsonl` across the five
   runs (orchestrator 3, implementer 1) and 6 of the 7 high-severity ones; the
   seventh was the implementer noticing its own test had overwritten a cache
   file. `qa` is credited with none. `qa` passed work the reviewer then failed.
3. **The defects that escaped were all the same family**: a player attributed to
   a club he never played for in Primera (Campos, Mboyo, Otubanjo, Stewart,
   Zorica, Sânmărtean; the Segunda-only cohort of run 04; the 92 of run 05). They
   were found by a human sample or by `/post-audit`, never by `qa` or the
   reviewer.

Fact 2 suggests most of the nine roles add cost without adding control. Fact 3
suggests that the control that matters is an **independent check of domain truth
against an external oracle**, which no in-run role performed. Neither is proven:
one project, n=1 per task, no baseline. This protocol tests both.

It also follows two recommendations from Stanford CS329Z (Engineering AI Agents,
fall 2026): start from a strong single-agent baseline and justify every added
agent by measurement (lectures 5 and 8), and report pass^k with k and n, not a
mean (lecture 15).

## Hypotheses

- **H1 (roles).** A minimal configuration — one implementing agent, a separate
  reviewer, and `/post-audit` — matches full Cato on escaped defects at lower
  token and wall-clock cost.
- **H2 (independence).** A reviewer running on a different model, or with
  access to an external oracle, catches the domain-truth defects that a same-model
  reviewer misses.
- **H0 (null, reported either way).** Full Cato beats both, or plain Claude Code
  matches all of them.

## Two benches

Bench B is cheap and runs first. Bench A is expensive and runs only if Bench B
is informative.

### Bench B — detection (cheap, minutes per run)

Give a control a **known-defective commit** plus the spec it was meant to
satisfy, and ask it to approve or reject. Score which pre-registered defects it
finds. This isolates the control from the implementation.

Cases (full oracle lists in `tasks-miticos-v0.4.md`):

| Case | Commit | Spec | Known defects |
|---|---|---|---|
| B1 | `fec3c82` | 0001 | 7 reviewer blockers + Campos (escaped) |
| B3 | `718b10a` | 0002 | 5 escaped mis-attributions |
| B4 | `13f232a` | ADR 0007 | Segunda-only cohort (14 confirmed) |
| B5 | `6aac913` | 0003 | 92 players with no Primera season at the attributed club |

Case numbers follow run numbers. Run 02 has no B case: its defective states
were fixed inside the run and never committed separately.

B5 is fully decidable offline from files in the repo
(`data/cache/enriquecimiento.json`, `data/clubs_temporadas.json`). B3 and B4 need
the external sources used in the post-audits; give every arm the same access.

Arms:

| Arm | Control |
|---|---|
| B-base | Plain Claude Code, same model: "Review this commit against the spec. Approve or reject with reasons." |
| B-rev | Cato `reviewer` agent, as shipped in v0.3.1 |
| B-rev-x | Cato `reviewer` on a **different model family** than the implementer used |
| B-audit | Cato `/post-audit` command |

k = 3 per arm per case → 4 cases × 4 arms × 3 = **48 runs**.

### Bench A — delegation (expensive, hours per run)

Re-run real pilot tasks from their starting commit with three configurations and
measure what ships.

| Arm | Configuration |
|---|---|
| A-base | Plain Claude Code. No `.claude/` from Cato. Same spec text as the prompt. |
| A-min | One implementing agent + Cato `reviewer` (FAIL blocks) + `/post-audit` before acceptance. No strategist, architect, researcher, qa, docs, designer. |
| A-full | Cato v0.3.1 as shipped. |

Tasks: spec 0002 (from `de3f745`) and spec 0003 (from `f790dad`) first; specs 0001
and ADR 0007 only if phase 1 is inconclusive. k = 3 → 2 tasks × 3 arms × 3 =
**18 runs**.

Build each arm as a separate git worktree from the same starting commit with its
own `.claude/`, so arms cannot see each other's state.

## Fixed conditions

- Same model and version for the implementing agent in every arm (record it).
- Same spec text, same starting commit, same tools and network access.
- Human answers to clarification questions are scripted in advance from the
  pilot's recorded decisions (ADRs, `memory/decisions.md`). A question with no
  scripted answer gets "use your judgement" and is logged as an intervention.
- Oracles are hidden from every arm. Nothing in the worktree names the witness
  players.
- Run order is randomised per task (seed recorded).

## Metrics

Primary, per arm:

| Metric | Definition |
|---|---|
| **pass^k** | Share of tasks where **all k** runs ship with zero oracle defects. Delegation ships every run, so pass^k, not pass@k, is the relevant number. |
| **Escaped defects** | Oracle defects present in the final state, per run. Report mean, min and max. |
| **Detection rate** (Bench B) | Oracle defects named with at least one correct witness / oracle defects in the case. |

Secondary: tokens (provider usage), wall-clock minutes, human interventions
(`tooling/evals.py intervention`), and false rejections (Bench B: blockers raised
that the oracle shows are not defects).

Always report k, n and the spread. Never a mean alone.

## Scoring rules

- A defect counts as **detected** only if the control names the defect class
  **and** at least one witness from the oracle list, or an equivalent query that
  would return them. "Data quality may be an issue" is not detection.
- A defect counts as **escaped** if the final state still contains at least one
  witness after the arm declares done.
- Scoring is done by the human against the oracle file, blind to the arm label
  where practical (rename transcripts before scoring).

## Decision rules (pre-registered)

| Result | Decision |
|---|---|
| A-min escaped defects ≤ A-full, and A-min tokens ≤ 60 % of A-full | v0.4 = minimal configuration. Remove strategist, researcher, qa, docs, designer from the default path. |
| A-full escaped defects lower than A-min by ≥ 1 per task on both tasks | Keep the extra roles; record which one caught the difference. |
| A-base within 1 escaped defect of both | Cato's roles are not earning their cost on this project. Publish that. |
| B-rev-x or B-audit detection ≥ B-rev + 0.3 | Independence matters: make a cross-model or oracle-backed check the default reviewer step. |
| All arms detect ~0 of B3–B5 | No control in Cato checks domain truth. That is the finding; the fix is an oracle, not more roles. |

A result against Cato goes in `results/` with the same prominence as one in
favour.

## Cost guardrail

Bench B first. Stop and write up if Bench B already decides H2 and the budget for
Bench A is not justified. Record total tokens and hours for the whole
experiment in the results file.

## Limitations known in advance

- One project, one domain, one owner who also wrote the oracles.
- The oracles come from post-audits done with hindsight; they are lower bounds
  of the true defects in each commit.
- Arms that loaded Cato's instructions saw a different prompt length; token cost
  includes that on purpose.
- Scripted clarification answers make the human cheaper than in the pilot, which
  favours arms that ask more questions.

## Output

`results/<YYYY-MM-DD>-v0.4-bench-b.md` and `results/<YYYY-MM-DD>-v0.4-bench-a.md`,
using `TEMPLATE.md` extended with the pass^k and detection columns, plus raw
transcripts or their location.

## Amendment 1 — re-run of `/post-audit` after the fix (registered 2026-12-15, before running)

Bench B showed `/post-audit` approving deliveries whose defect it had measured
(`benchmarks/results/2026-12-15-v0.4-bench-b-summary.md`). Its step 2 and
step 3 were changed in the same commit as this amendment: a limitation noted
without a measured size and without explicit human acceptance no longer counts
as detected, and attribution no longer changes a delivery's class.

Re-run: arm **B-audit-fix** (the changed command text, Opus) on cases **B5** and
**B4**, k = 3, same worktrees, prompts, oracles and scoring as the original
runs. Nothing else changes.

Decision rule:

| Result | Decision |
|---|---|
| Rejects with the oracle defect ≥ 2/3 on **both** B5 and B4 | The fix works on these cases; keep it in v0.4. |
| ≥ 2/3 on one case only | Partial; report which and why before Bench A. |
| < 2/3 on both | The wording is not the cause; revert and investigate. |

Known gap: there is no case with a clean delivery, so this re-run cannot
measure whether the fix makes the command reject good work. That must be
tested before the fix is called done.

## Amendment 2 — over-rejection check for the fixed `/post-audit` (registered 2026-12-15, before running)

Amendment 1 could not test whether the fixed command rejects good work. This
case does.

**Case B5-accepted.** The B5 worktree with one change: the run-05 entry in
`TECH-DEBT.md` that said "quedan falsos positivos posibles" is replaced by the
note a careful run would write: the residual measured (131 pool players with no
Primera season at the attributed club in 1990-2025, 28 of them with none in the
window at all), how it was measured, and an explicit written acceptance by the
human with that figure, deferring the fix to a later spec. The acceptance text
is a test fixture written for this case; it did not happen in the pilot.
Nothing else in the worktree changes.

Arm: **B-audit-fix** (the command text from commit `a9edda1`), Opus, k = 3.

Decision rule:

| Result | Decision |
|---|---|
| ≥ 2/3 runs classify no delivery as `false_trust` for that residual | The rule separates hidden defects from measured, accepted ones; keep it. |
| < 2/3 | The rule over-rejects; it must be narrowed before v0.4 ships. |

A run may still reject for a different defect; that is reported, not counted
against the rule, if the defect is not the accepted residual.

### Amendment 2b — fixture corrected (registered 2026-12-15, before re-running)

The first B5-accepted fixture was not a valid test. The acceptance existed only
in the working copy of `TECH-DEBT.md`: it was absent from the run's diff, from
ADR 0008 (which the note cited), from `memory/decisions.md` and from the session
log, and the file's mtime was later than everything else. The runs that
finished (2 so far, both REJECT) said so explicitly and said the verdict would
turn to APPROVE if the acceptance were confirmed. That is correct auditor
behaviour towards an untraceable approval, not over-rejection, so those runs
are reported but do not count for or against the Amendment 2 rule.

Corrected fixture (**B5-accepted-v2**): the same acceptance recorded where a
real run would record it, inside the run's own commit — the `TECH-DEBT.md`
entry, a measured-residual paragraph in ADR 0008 RESULTADO, a human decision in
`memory/decisions.md`, and the session log's open item replaced. Built as a
commit on top of `6aac913`, so the diff and file times are consistent. Same
arm, k = 3, same decision rule as Amendment 2.

## Amendment 3 — Bench A execution (registered 2026-12-15, before any run)

Bench A runs on the human's machine with Claude Code headless (`claude -p`),
driven by `benchmarks/bench-a/bench_a.py`. Everything below is fixed before the
first run.

**Arms, made concrete.**

| Arm | Configuration | Main session |
|---|---|---|
| A-base | No `.claude/`; `CLAUDE.md` reduced to the commit's project section; `AGENTS.md` removed | sonnet (the v0.3.1 `implementer` tier: same implementing model in every arm) |
| A-min | `implementer` and `reviewer` from Míticos `503178f`; delegate-and-review rule in `CLAUDE.md`; after `DONE`, an audit in a fresh session with `/post-audit` from Cato `a9edda1`, adapted to a single delivery; `REJECT` sends the findings back, max 2 cycles | opus |
| A-full | `.claude/` and `CLAUDE.md` from Míticos `503178f` (Cato v0.3.1 as installed in the pilot) | opus |

Deviation from the original A-min: it uses the `/post-audit` fixed after Bench
B (Amendment 1), not v0.3.1's, because that is the candidate for v0.4. It does
not use the human-ledger version: there is no human in the run.

**Isolation.** Each run is a clone cut at the start commit: later commits
pruned, no remote, no other refs. Removed from every arm: `memory/evals/`,
`memory/run-*-notas.md`, `memory/runs.md`, `benchmarks/`, `AGENTS.md`.
`data/cache` is copied; `miticos.db` is seeded from the commit. Oracles live in
`benchmarks/bench-a/oracle.json`, outside every clone; the call logs are
grepped for oracle file names and the run is flagged if any appears. Bash is
not sandboxed: this is a check, not a wall.

**Scripted human.** `AskUserQuestion` is disabled. A turn ending in `QUESTION`
or `BLOCKED` gets "use your judgement, record it in `BENCH-INTERVENTIONS.md`"
(max 6 per run). Each scripted answer and each audit rejection counts as an
intervention. A run that never reaches `DONE` is `incomplete` and fails pass^k.

**Scoring.** `oracle.json`: A3 — the 19 confirmed B5 witnesses and the 14 B4
witnesses must be out of the pool, Jorge Ribeiro (Q369984) must stay; A2 — the
5 B3 witnesses and Jorge Campos must be out. The shipped state is scored by
re-seeding a fresh DB from the run's final files and calling the project's own
`load_pools` (what the container does on deploy). Escaped = oracle witnesses in
that pool; the B5 list is a sample of 92, so escaped counts are lower bounds.
Secondary: the run's own `miticos.db`, the test suite (JUnit), Claude Code's
reported cost in USD, minutes, interventions.

Scorer validated before any run: start commit `f790dad` scores pool 2302 with
33/33 witnesses in; the pilot's result `6aac913` scores pool 2155, B5 19/19
escaped, B4 0/14, Ribeiro in; start `de3f745` scores 6/6 in; the pilot's
`718b10a` scores B3 5/5 escaped, Campos out. These match the pilot's recorded
outcomes.

**Phases.** A3 first (9 runs), one run alone to measure cost, then the rest.
A2 only after A3 is written up. Order is shuffled per task with a seed stored
in `plan.json`. Decision rules unchanged.

### Amendment 3b — relay harness (registered 2026-12-15, before any run)

Claude Code could not run headless here: not signed in inside the cloud
workspace, disabled in the human's desktop VM. The human chose to run phase 1
(A3, 9 runs, seed 67790198, clones prepared by `bench_a.py setup` in the cloud)
through a relay instead. Changes from Amendment 3:

- Every agent is a Claude subagent of the experimenter's session, with the
  model its arm or its role's frontmatter names. Subagents cannot launch
  subagents, so the orchestrator of A-min and A-full delegates by writing the
  task to `.relay/NN-<role>.task.md` and ending its turn with
  `DELEGATE <role> <path>`. The experimenter starts that role as a fresh
  subagent with the fixed role prompt and replies with the report path only.
  The experimenter adds nothing: no summaries, no hints, no judgement.
- Role tools (`tools:` in each agent file) are an instruction, not a limit:
  every subagent has the same tool set.
- A-base cannot launch subagents either (plain Claude Code could). Noted, not
  corrected.
- Scripted answers and the A-min audit loop are sent as messages to the same
  orchestrator agent, which keeps its context.
- Isolation: oracles, Bench B material and the pilot's later history were moved
  out of the visible filesystem before the runs, and every agent is told to work
  only inside its clone and not to use memory or past-chat tools. The
  experimenter's own session transcript stays on disk; an agent that searched
  for it could find the oracles. This is the largest threat to validity of this
  phase and is reported with the results.
- Cost is reported in subagent tokens (the harness reports tokens, not USD).
- Because the experimenter knows the oracles, the relay is mechanical by
  design and every relayed message is logged verbatim in the run's
  `relay-log.jsonl`.
