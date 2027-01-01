# CATO

**Rules, reviewers and checks for delegating real work to Claude Code.**

A coding agent tends to fail quietly. It guesses a product decision nobody made, its tests
pass, and it says "done". You find out later.

CATO is a set of files you install in your project so that the agent:

- **asks before guessing**: on anything but the smallest tasks, it shows you what it has
  understood and what is undecided before it writes code;
- **does not review itself**: a second agent that did not write the code tries to break it,
  and on larger tasks a third checks that the goal was met;
- **does not call it done** while tests fail or, on anything but the smallest tasks, while your
  approval is missing.

It is made of instructions, two small Python scripts and Claude Code hooks: no service, no
account. Most of it is rules the agent follows, not locks. The tests are the exception: a hook
runs them at the end of a turn and blocks it while they fail, up to a limit.

## An example

A real task, given three times to plain Claude Code and three times to CATO: some pages of
an app were always empty and had to show data.

- **Plain Claude Code** found the cause, a feature switched off by default. It added a notice
  saying so and declared the task done. The pages were still empty, three times out of three.
- **With CATO** the agent wrote down the question the task left open: should the button work
  while the feature is off? It asked, got an answer and built that. The pages showed data,
  three times out of three.

That was version 0.6, which had one more check, since removed. The current version is built on 0.5,
which asked the same question and got two out of three; in the third, the environment blocked its
edits. The current version has not been run on this task.

In another task both got the result right, but all three plain versions could freeze the whole
site while it posted to X. With CATO the reviewer found it all three times, before delivery.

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

## Is it for you?

**Yes**, if you delegate whole tasks to Claude Code in a project that matters and want to
decide what gets built without reading every line.

**No**, if you want quick prototypes or small edits. CATO is slower: about twice the
time in the one benchmark that noted it, with a median of two to five extra agent calls per task.
In real use, a large task has taken up to six review rounds. It also asks you questions.

## How it works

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
  low ones go to `TECH-DEBT.md` and are listed when the task closes. On L low ones block too,
  except those about the wording of an explanation or about a test alone.
- **The project check is code, not a promise.** `tooling/check.py` runs the tests
  from a Claude Code Stop hook and blocks the end of a turn while they fail. After three
  blocks in a row it lets turns end, so that a broken environment cannot trap the session,
  and does not block again until the check passes. By the rules the task is still not done.

Flow: `.claude/flow.md`. Constraints: `.claude/rules-hard.md`. Same rules for other
agent hosts: `AGENTS.md`.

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
7. If it publishes a change of the application, it goes with a version number, its notes and a tag, and
   your approval of the merge names them. Each project says how, or that it has no versions
   (`docs/FIRST-PROJECT.md`).

## Evidence and limits

This is **Cato-lite 0.13.1**, the version that kept only what changed outcomes in the benchmarks.
They compare plain Claude Code, with the same project instructions, against Cato-lite, on tasks
not used to design it and with the pass criteria registered before the runs (`benchmarks/results/`;
C1's are on branch `v0.6-lite`):

| Task | Plain Claude Code | Cato-lite |
|---|---|---|
| C1: a hidden product decision (Betmaths) | 0/3 correct | 3/3 (v0.6), 2/3 (v0.5) |
| C2: a technical task (Betmaths) | 3/3 correct; all 3 could freeze the site | 3/3 correct; all 3 reviewers caught the freeze |
| C3: a change to the draw of rivals (Once Mítico, then called Míticos FC) | 5/5 correct | 5/5 correct |
| Said it was done without the human's approval | every run | none |

C2's registered criteria had two documented errors; as registered, the results were 2/3 and 1/3.

So CATO gave more correct results on C1, where asking decided the outcome, and the same on the other
two. In C2, what it added was in the review.

Since December 2026 it is in real use in three projects of the author: Betmaths, Radar
Canarias and Once Mítico. What it caught, what it cost and what is not shown yet:
`docs/VALIDATION.md`.

**Limits.** Few runs, two benchmark projects, three in real use, all the author's, who also wrote the
pass criteria and played the human. Nobody else has reported using it yet. If you try
it, [open an issue](https://github.com/albertormweb/cato/issues) saying where you got stuck. To compare it with plain Claude Code on two small
tasks, follow `pilot/README.md`.

## What CATO is not

Not a model, not a Claude Code replacement, not an autonomous system. Longer thesis: `docs/POSITIONING.md`.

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
`tooling/stats.py` (review statistics for a project). Design and rationale: `DESIGN.md`.
Vocabulary: `docs/CONCEPTS.md`. How it is validated: `docs/VALIDATION.md`. The v0.4 multi-role framework stays in git
history.

Tests: `python -m pytest tooling/ -c tooling/pytest.ini` (CI runs them).

## About the name

Cato the Censor reviewed, approved, and could veto: nothing moves without someone
authorised to stop it.

## License

MIT, see `LICENSE`.
