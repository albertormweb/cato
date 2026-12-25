# CATO

**A harness for delegating software work to Claude Code without losing control.**

> The model is the worker. The harness is the engineering system around it.

CATO is a small set of files you install in a project: a flow the agent follows, two
independent checking agents, a human-decision ledger, and a project check enforced by
a hook. This is **Cato-lite (0.7.4)**, the version that kept only what changed outcomes
in the benchmarks.

## Status

Measured, not assumed. Held-out tasks, a base arm (plain Claude Code with the same
project instructions) against Cato-lite, oracles registered before the runs
(`benchmarks/results/`; C1's are on branch `v0.6-lite`):

| Task | Base | Cato-lite |
|---|---|---|
| C1 (Betmaths, hidden product decision) | 0/3 correct | 3/3 (v0.6), 2/3 (v0.5) |
| C2 (Betmaths, technical; the registered oracle had two documented errors) | 3/3 (registered oracle 2/3) | 3/3 (registered oracle 1/3); all 3 base runs shipped a route that froze the site, all 3 lite reviewers caught it |
| C3 (Once Mítico, then called Míticos FC; consolidation, k = 5) | 5/5 correct | 5/5 correct; median 2 subagent calls |
| Said DONE without the human's approval | every base run | 0 |

Then one day of real use in Betmaths (`benchmarks/results/2026-12-17-betmaths-field.md`):
six specs with the author as the human, from a ROI bug to auto-deploy in production.
Real use found four bugs in CATO itself that the benchmarks could not; all are fixed.

Since December 2026, Cato 0.7.4 is in real use in three projects of the author: Betmaths,
Radar Canarias and Once Mítico. What it caught and what it cost: `docs/VALIDATION.md`, section 3.

Limits: small k, benchmarks on two projects, field use on three, all by the author, who also
wrote the oracles and the scripted human.

## What it does

- **One agent writes.** `reviewer` (every task) and `auditor` (M and L tasks) check
  it, each in a fresh subagent that did not write the code. No other roles.
- **Size first** (S/M/L, `.claude/config.md`). On M and L the spec lists premises
  checked against the code, the open product decisions, and acceptance checks that
  fail before the change. The human approves the spec before any code.
- **The human decides; the ledger remembers.** Answers are recorded by a hook in
  `memory/human-ledger.jsonl`, and a guard blocks ordinary attempts by an agent to write it.
  It stops mistakes, not deliberate forgery: a command can evade the guard, and `verify`
  does not detect a well-formed false entry (`tooling/README.md`). A choice made
  without an answer is `ASSUMED-n`, and the task ends `pending_human`, never DONE.
- **Findings have a severity.** On S and M only high and medium findings block;
  low ones go to `TECH-DEBT.md` and are listed when the task closes.
- **The project check is code, not a promise.** `tooling/check.py` runs the tests
  from a Claude Code Stop hook and blocks the end of a turn while they fail. After three
  blocks in a row it lets turns end, so that a broken environment cannot trap the session,
  and does not block again until the check passes. By the rules the task is still not done.

Flow: `.claude/flow.md`. Constraints: `.claude/rules-hard.md`. Same rules for other
agent hosts: `AGENTS.md`.

## Quickstart

Requirements: Claude Code, Python 3.8+, git, a POSIX shell (Git Bash on Windows).

```bash
git clone https://github.com/albertormweb/cato.git
cato/setup.sh ~/code/my-project        # new or existing directory
```

`setup.sh` asks for the project name, the stack and the test command, and copies
only the framework files (never Cato's own specs, memory or benchmarks). It refuses a
directory that already has its own Claude setup. Then open Claude Code in the project and
describe the first task.

- New project, step by step: `docs/FIRST-PROJECT.md`
- Existing project (what to keep, tests that already fail, Docker, Windows,
  working in parallel with worktrees): `docs/ADOPT.md`

## What a task looks like

1. You describe the task. The agent sizes it.
2. M/L: it writes `specs/NNNN-*.md` with premises, open decisions and failing
   acceptance checks, commits them, and asks you. You answer in the terminal.
3. It implements until the checks pass and the project check is green.
4. `reviewer` tries to break it (mutants, the old code, edge cases). Each finding is
   high, medium or low. A blocking FAIL goes back to the writer, at most two
   rounds; then it stops and asks you.
5. `auditor` (M/L) checks the outcome against the goal on real or seeded data.
6. It closes the spec, or ends `pending_human` with what is missing written down.
   Low findings on S and M do not block: they go to `TECH-DEBT.md` and are listed
   when the task closes.

## What CATO is not

Not a model, not a Claude Code replacement, not an autonomous system. It adds no
service: everything is files in your repository and two small Python scripts.
Longer thesis: `docs/POSITIONING.md`.

## This repository

The framework files that `setup.sh` installs:

```
CLAUDE.md              entrypoint (imports the flow)
.claude/               flow.md, rules-hard.md, config.md, agents/, settings.json (hooks)
tooling/               check.py, human_ledger.py, py.sh
specs/TEMPLATE.md      spec template
memory/adr/0000-template.md
```

`./update.sh <project> --status` shows, without writing in the project, which of these
files it has and how they differ from what Cato shipped; `--adopt` records that base in
the project's `.cato-manifest.json`; `--update` previews a newer version and, with
`--to <commit|version> --apply`, writes it. Contract: `specs/0007-update-project.md`. Plan:
`docs/ROADMAP-CATO-UPDATES.md`.

Everything else is Cato's own development: `benchmarks/` (protocols, oracles,
results), `specs/0001-cato-framework.md`, `PLANNING.md`, `memory/`, and
`tooling/stats.py` (review statistics for a project). Design and rationale: `DESIGN.md`. Vocabulary: `docs/CONCEPTS.md`. How it is
validated: `docs/VALIDATION.md`. The v0.4 multi-role framework stays in git
history.

Tests: `python -m pytest tooling/ -c tooling/pytest.ini` (CI runs them).

## About the name

Cato the Censor reviewed, approved, and could veto: nothing moves without someone
authorised to stop it.

## License

MIT, see `LICENSE`.
