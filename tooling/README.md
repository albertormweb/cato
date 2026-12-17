# Tooling

Scripts that enforce what instructions cannot. `setup.sh` copies the first three
into every project; the rest maintain this repository.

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
treats "no tests collected" as a pass with a note. A command that cannot start
is a CHECK FAIL, not a crash.

## `human_ledger.py` (installed in projects)

The record of human decisions, written by hooks (`.claude/settings.json`), never
by agents: decision messages (`UserPromptSubmit`) and `AskUserQuestion` answers
(`PostToolUse`), hash-chained in `memory/human-ledger.jsonl`. Messages the
harness injects (subagent hand-backs, task notifications) are never recorded.
A `PreToolUse` guard blocks agent writes to the ledger, the hook configuration,
this script and `py.sh`. Tamper-evident, not tamper-proof: agents run as the
same OS user.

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

## v0.4 measurement tooling

`evals.py` (task evidence, interventions, post-audits, metrics; see
`docs/EVALS.md`), `trust_score.py` and the `/post-audit` command belong to the
v0.4 flow. They still work and are tested, but the lite flow does not use them
and `setup.sh` does not install them.

## Tests

```bash
python -m pytest tooling/ -c tooling/pytest.ini
```

Requires `pytest` and a POSIX `sh` (for `py.sh`; skipped without one).
