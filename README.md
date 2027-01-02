# CATO

**Rules, reviewers and checks for delegating real work to Claude Code.**

A coding agent tends to fail quietly. It guesses a product decision nobody made, its tests pass, and it says "done". You find
out later. CATO is a set of files you install in your project so that the agent:

- **asks before guessing**: on anything but the smallest tasks, it shows you what it has understood and what is undecided
  before it writes code;
- **does not review itself**: a second agent that did not write the code tries to break it, and on larger tasks a third checks
  that the goal was met;
- **does not call it done** while tests fail or, on anything but the smallest tasks, while your approval is missing.

It is made of instructions, Python scripts without dependencies and Claude Code hooks: no service, no account. Most of it is rules the
agent follows, not locks.

## How it works

```mermaid
flowchart LR
    You -->|task| Writer["Writer: your Claude Code session"]
    Writer -->|"spec: premises, open decisions, failing checks"| You
    You -->|approval| Ledger[("Ledger of your decisions")]
    Writer -->|code| Check["Project check, run by a hook"]
    Check --> Reviewer
    Reviewer -->|findings| Writer
    Reviewer -->|PASS| Auditor
    Auditor -->|REJECT| Writer
    Auditor -->|APPROVE| Close["check.py --close"]
```

1. You describe the task and the agent sizes it: S, M or L (`.claude/config.md`). S skips the spec and the auditor.
2. On M and L it writes a spec: what it checked against the code, what is undecided, and acceptance checks that fail today. You
   answer in the terminal, and a hook records it.
3. It builds until the checks pass. A hook runs your tests at the end of each turn and blocks it while they fail, up to three
   times in a row.
4. `reviewer`, and on M and L `auditor`, check it, each in a fresh subagent. What blocks goes back to the writer, with a limit of
   rounds; then you decide.

The rules are in `.claude/flow.md` and `.claude/rules-hard.md`. Other agent hosts can use `AGENTS.md`: the rules, without the hooks.

## Is it for you?

**Yes**, if you delegate whole tasks to Claude Code in a project that matters, and want to decide what gets built without reading
every line.

**No**, if you want quick prototypes or small edits, or cannot stop to answer questions. CATO is slower and costs more: in the benchmarks
it typically took 2 to 5 times as long as an agent without it, and once 7, without counting the time a person takes to answer, and the task where it did
better was the slowest. In the author's projects, `reviewer` and `auditor` were about a third of the cost, and a large task has taken up to six
rounds of review.

## Install

You need Claude Code, Python 3.8+, Git and a POSIX shell (Git Bash on Windows, where `python3` may be `python`).

```bash
git clone https://github.com/albertormweb/cato.git
cato/setup.sh ~/code/my-project        # new or existing directory
```

**Before you commit**: CATO saves in `memory/human-ledger.jsonl`, whole, your messages with words such as "approve" or "accept" and your answers to the
agent, next to a path with your user name. In a public repository, keep that file out of Git: `docs/FIRST-PROJECT.md` says how.

It asks for a name, the stack and your test command, and refuses a directory that already has its own Claude setup. Commit the
result, open Claude Code there and describe the first task. Step by step: `docs/FIRST-PROJECT.md`. Existing project:
`docs/ADOPT.md`.

## Update

From Cato's folder, after `git pull`. Nothing in your project is replaced without `--apply`, and nothing is committed for you.

```bash
./update.sh ~/code/my-project --adopt      # once: writes .cato-manifest.json, the installed version
git -C ~/code/my-project add .cato-manifest.json
git -C ~/code/my-project commit -m "Adopt Cato's manifest"
./update.sh ~/code/my-project --update     # preview, and the command that applies it
```

With several projects:

```bash
python3 tooling/projects.py add ~/code/my-project ~/code/other
python3 tooling/projects.py status         # who is behind
python3 tooling/projects.py update         # preview for all
```

Your own changes are kept; where both sides changed a file, it stops and you choose. Details: `tooling/README.md`.

## Check a task

In the project, with everything committed:

```bash
python3 tooling/check.py                # your tests
python3 tooling/check.py --close 0007   # is the task of spec 0007 complete?
```

`--close` reads the spec, the reports, your recorded decisions and Git, and says what is missing, such as anything that changed after
the last review. It does not judge whether the reports are right.

## See what it costs

From Cato's folder. It reads the transcripts that Claude Code keeps on your computer, and nothing leaves it.

```bash
python3 tooling/costs.py ~/code/my-project --by agent   # or task, month, run, size, cato
python3 tooling/stats.py ~/code/my-project              # rounds, rejections and findings
```

The totals are measured, at the list prices of the API. The split by task is an estimate, and what nobody can tell is shown as "not
attributed": more than half of the main session in the author's projects. Of what it does give to a task there, about 7% did not agree with the
reference, and a third of the tasks were more than 10% off (`benchmarks/results/2027-01-01-cost-attribution.md`).

## Results

This is **Cato-lite 0.14.0**, and **no benchmark has been run with this version, nor in Claude Code as you would use it**. In December 2026 the author
compared earlier versions with an agent without CATO. The agents were subagents of the author's session, which passed the messages between them and
imitated the hooks. The answers of the human were a script. The pass criteria were written before the runs.

| Task | CATO version | Without CATO | With CATO |
|---|---|---|---|
| A hidden product decision | 0.6 | 0/3 correct | 3/3 |
| The same | 0.5 | 0/3 (the same runs) | 2/3 |
| Two tasks already used to design CATO | 0.5 | 0/6 (earlier runs) | 1/6 |
| A technical task, by the criteria as written | 0.7 | 2/3 | 1/3 |
| The same, with two errors of the criteria corrected after the runs | 0.7 | 3/3 | 3/3 |
| A change to a game's draw | 0.7 | 5/5 | 5/5 |

- **Correct results**: better only in the first task, where asking the human decided the outcome. Version 0.6 had one more check, since
  removed; the current one is built on 0.5. Version 0.4 did not improve them in a new task.
- **Saying that it is done**: without CATO the agent said so in every one of these runs, also the wrong ones. With CATO none did, and none could: nobody had
  approved their specs. Five stopped at the limit of reviews, and in two the environment blocked the edits.
- **Review**: in the technical task, the three versions without CATO could freeze the whole site, and with CATO the reviewer caught that each time. The
  `auditor` was not reliable: it approved some deliveries and rejected others with the same defect.

In daily use in the author's projects, the reviewer has found real defects with every test passing. Every benchmark, with its
times and limits: `docs/VALIDATION.md`. What you can check yourself from this repository: `docs/EVIDENCE.md`.

## Limits

- Few runs, in projects of one person, who also wrote the criteria and played the human. **Nobody else has reported using it yet.**
- The rules are instructions, and a model can ignore them. The hooks and the ledger stop mistakes, not someone who wants to get
  around them (`tooling/README.md`).
- What the same work costs without this version is not known. Version 0.4 used from 4 to 33 times the tokens
  (`docs/VALIDATION.md`).
- The hooks only work in Claude Code.

## Take part in the pilot

Two small tasks on an invented app, one with CATO and one without, and a form: `pilot/README.md`. Getting stuck is a useful result
too. For anything else, [open an issue](https://github.com/albertormweb/cato/issues).

## This repository

`setup.sh` installs `CLAUDE.md`, `.claude/`, four scripts (`tooling/check.py`, `tooling/human_ledger.py`, `tooling/py.sh`,
`tooling/safety.py`) and templates. The rest is Cato's own development: `specs/`, `memory/`, `benchmarks/` and `PLANNING.md`. Design: `DESIGN.md`. Vocabulary:
`docs/CONCEPTS.md`. Longer thesis: `docs/POSITIONING.md`. Plan for updates: `docs/ROADMAP-CATO-UPDATES.md`.

Tests: `python3 -m pytest tooling/ -c tooling/pytest.ini`. Cato the Censor reviewed, approved, and could veto. MIT, see `LICENSE`.
