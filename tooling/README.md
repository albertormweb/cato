# Tooling

Scripts that enforce what instructions cannot. `setup.sh` copies the first three
into every project; the rest maintain or measure from this repository.

## `check.py` (installed in projects)

Runs the project check from `.claude/check.json` and, with `--hook`, acts as the
Claude Code Stop hook: blocks the end of a turn while the check fails, up to a cap.

```bash
python tooling/check.py          # print CHECK PASS / CHECK FAIL
python tooling/check.py --hook   # what the Stop hook runs
```

`.claude/check.json`:

```json
{"command": ["python", "-m", "pytest", "-q"], "known_failures": ".claude/check-known-failures.txt"}
```

With pytest it deselects the known failures (one test id per line), ignores the
agents' scratch directories (`_review/`, `_audit/`, `.relay/`, `.worktrees/`) and
treats "no tests collected" as a pass with a note, unless the project has test files: then
the check fails, because the command does not see them or leaves them all out. If every
test is a known failure, it still passes. A command that cannot start
is a CHECK FAIL, not a crash.

With `releases` in the same file it also prints a notice, which never changes the result, when the branch that
publishes has changes of the application in no `v<number>` tag of any branch, or when `releases` cannot be used (its
`version_file` does not exist, for example). It does not use the network. Commits that only touch
documents, tests, `docs/`, `specs/`, `memory/`, `.claude/`, `tooling/`, `.github/` or the paths in `not_application`
do not count. Tests are the folders `tests`, `test` and `__tests__`, and files named `test_*.py`, `*_test.py`, `*.test.*` or
`*.spec.*`. Tag the commit that is published: if a branch is tagged and then squashed, the squashed commit is new and the
notice counts it.

```json
"releases": {"branch": "master", "version_file": "app/version.py", "github_release": true,
             "not_application": ["scripts/deploy"]}
```

## `human_ledger.py` (installed in projects)

The record of human decisions, written by hooks (`.claude/settings.json`), never
by agents: decision messages (`UserPromptSubmit`) and `AskUserQuestion` answers
(`PostToolUse`), hash-chained in `memory/human-ledger.jsonl`. Messages the
harness injects (subagent hand-backs, task notifications) are never recorded.
A `PreToolUse` guard blocks agent writes to the ledger, the hook configuration,
this script and `py.sh`.

It protects against mistakes, not against deliberate forgery, because agents run as the
same OS user and the guard matches text:

- `verify` finds an entry edited, or removed or reordered in the middle. It does not find an
  entry added with a correct hash, the last entry edited with its hash recomputed, the last
  entries deleted, or a full rewrite.
- `verify --transcripts` also looks for each typed message in Claude Code's transcript. It
  only warns, and it does not check the answers to questions.

```bash
python tooling/human_ledger.py verify [--transcripts]
python tooling/human_ledger.py find "131"
python tooling/human_ledger.py show HL-3
```

## `py.sh` (installed in projects)

Runs a hook script with the first working Python 3 (`python3`, then `python`),
because many Windows machines have only `python` or a `python3` stub.

## `sync_rules.py`

Keeps the portable copies of `AGENTS.md` identical:
`.cursor/rules/cato.md`, `.clinerules/cato.md`, `.github/copilot-instructions.md`.

```bash
python tooling/sync_rules.py          # check; exit 1 if stale
python tooling/sync_rules.py --fix    # rewrite the copies
```

## `project_status.py`, `manifest.py` and `project_update.py` (Cato only)

Status, adoption and update of Cato in a project, run through `update.sh`:

```bash
./update.sh ../my-project --status   # report, writes nothing
./update.sh ../my-project --adopt    # creates .cato-manifest.json, nothing else
./update.sh ../my-project --update   # preview of an update, writes nothing
./update.sh ../my-project --update --to <commit|version> --apply
```

`--status` finds the commit of this repository that declares the project's version and
fits its files best, and classifies every path Cato installs or shares. `--adopt` records
that commit and its file hashes, only when the status is 0; it never replaces an existing
manifest, and adopting again changes nothing. None of the three runs anything from the
project or follows links inside it.

`--update` compares each file in three versions: the base the manifest names, the project's
and the target's. What only Cato changed is updated; what only the project changed is kept;
what both changed stops the whole update until the human settles it and repeats with
`--keep <file>`. `CLAUDE.md` is never edited, only announced. `--apply` starts only if every
file it would replace or remove is committed in the project, puts everything back if a write
fails, and commits nothing. After a power cut, run it again; or go back with Git and delete
any `*.cato-tmp` it left. Work in a worktree if an agent is using the project.

Exit codes: `0` done, or nothing to decide; `1` something to decide (a framework file modified,
missing or a link; a shared file missing or without what Cato needs in it; a manifest that
does not fit); `2` wrong use; `3` origin not verified; `4` something could not be read or
written. Contracts: `specs/0002-project-status.md`, `specs/0003-adopt-manifest.md`,
`specs/0007-update-project.md`.

## `stats.py` (Cato only)

Review statistics for a project, read from its `memory/agent-log.md`: per task,
reviewer rounds and FAILs, the auditor's verdicts, and findings by severity (from
the HANDOFF `findings:` line, Cato 0.7.1+). It is how the severity rule is
measured; it is not installed in projects.

```bash
python tooling/stats.py ../my-project          # table
python tooling/stats.py ../my-project --json
```

The v0.4 measurement tooling (`evals.py`, `trust_score.py`, `/post-audit`) was
removed in 0.7.1; tag `v0.4-evals` keeps it.

## Tests

```bash
python -m pytest tooling/ -c tooling/pytest.ini
```

Requires `pytest` and a POSIX `sh` (for `py.sh`; skipped without one).
