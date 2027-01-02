# Adopting cato-lite in an existing project

What changes when the project already has code, tests and habits. Learned in
Betmaths (2026-12-17), where it was first done by hand; Radar Canarias and Once Mítico
followed with `setup.sh` (2026-12-25).

## Install

On a branch of the project:

```bash
git checkout -b cato-lite
/path/to/cato/setup.sh .
```

`setup.sh` copies the framework files (`.claude/`, `tooling/check.py`,
`tooling/human_ledger.py`, `tooling/py.sh`, `tooling/safety.py`, `specs/TEMPLATE.md`), writes `CLAUDE.md`
with the project's previous one appended under `## Project details`, creates
`memory/`, `PLANNING.md` and `TECH-DEBT.md` if missing, adds the `.gitattributes` and
`.gitignore` lines, and removes a `.gitignore` line that ignores all of `.claude/`.
It refuses to run if the project already has its own Claude setup (`.claude/settings.json`,
agents, skills or commands), `tooling/check.py` or `tooling/safety.py`; a `.claude/settings.local.json` alone
is kept as it is.

If the project had its own subagents or skills in `.claude/`, move them aside first
and keep what they knew in `CLAUDE.md` or `docs/`. Betmaths lost its deploy
procedure by deleting its old skills.

**Before you commit**: Cato saves in `memory/human-ledger.jsonl`, whole, your messages with words such as "approve" or "accept" and your answers to the agent, next to a path with your user name.
In a public repository, or if you do not want to share them, keep that file out of Git: `docs/FIRST-PROJECT.md`, "What it records of what you write".

After committing, record the installed version from Cato's folder, so that later versions can be
applied with `--update` (`tooling/README.md`):

```bash
./update.sh /path/to/project --status   # what it has; writes nothing
./update.sh /path/to/project --adopt    # creates .cato-manifest.json, nothing else; commit it
```

If you install in a worktree, `setup.sh` runs `git init` there, because `.git` is a file. It
changed nothing in the shared repository when it was tried.

## Project check

Write `.claude/check.json` with the command the project already uses to test. Run it
once on the starting commit: list the tests that already fail in
`.claude/check-known-failures.txt` and note them in `TECH-DEBT.md`, so the Stop hook
blocks only on new failures. If the tests only run in Docker, use
`["docker", "compose", "exec", "-T", "<service>", "python", "-m", "pytest", "-q"]`
and keep the containers up while you work.

If the project publishes versions, add `releases` to the same file (`docs/FIRST-PROJECT.md`). Keep the
number in one file, and make the others read it. Changes already published since the last tag show up in
`python3 tooling/check.py` until a version covers them. Paths that are not the application, such as deployment
scripts, go in `"not_application": ["scripts/deploy"]`; patterns work too (`"*/fixtures/*"`).

## Before the first session

- A local, untracked `.claude/settings.json` (plugins, permissions): move its content
  to `.claude/settings.local.json` before running `setup.sh`.
- Plugins that bring their own process (for example `superpowers`) still load. They
  did not conflict with the flow in Betmaths, but they are not part of it.
- Check that `python3 tooling/human_ledger.py verify` prints `OK 0 entries`.

## Parallel work: one worktree per extra writer

The writer's session owns the main checkout: its branch, its index and its uncommitted
files. Anything else that has to change the repo at the same time (another agent, a
sync from CATO, a quick fix by hand) works in its own worktree:

```
git worktree add .worktrees/<name> <base-branch>    # or -b <new-branch>
# change, test, commit there
git worktree remove .worktrees/<name>
```

Keep `.worktrees/` in `.gitignore`. Two rules: never check out the branch the writer is
on, and remove the worktree when done (its metadata records an absolute path that other
machines or shells cannot resolve). In Betmaths a CATO fix reached `develop` this way
while the writer kept working on its feature branch.

A Claude Code session opened in a worktree records decisions in that worktree's ledger, not in the
main checkout's. When a spec cites an `HL-<n>` from it, say which session it belongs to.
