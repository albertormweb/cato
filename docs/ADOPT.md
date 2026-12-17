# Adopting cato-lite in an existing project

`setup.sh` starts a new project from this template. For a project that already exists,
copy the flow in by hand, on a branch. This is what was done in Betmaths (2026-12-17).

## Files to copy

| From this repo | To the project | Notes |
|---|---|---|
| `.claude/` (flow, rules, config, agents, commands, settings.json) | `.claude/` | Replaces the project's own subagents and skills. Keep what they knew in `CLAUDE.md` or `docs/`, not in deleted files (Betmaths lost its deploy procedure this way). |
| `tooling/check.py`, `tooling/human_ledger.py`, `tooling/py.sh` | `tooling/` | |
| `specs/TEMPLATE.md` | `specs/` | |
| `CLAUDE.md` | `CLAUDE.md` | Fill `<PROJECT_NAME>` and `<STACK>`, then append the project's previous CLAUDE.md under `## Project details`. |
| `.gitattributes` lines for `*.sh` and `*.jsonl` | `.gitattributes` | On Windows, CRLF breaks `py.sh` and the ledger. |

Create `memory/adr/`, `memory/decisions.md`, `memory/agent-log.md`,
`memory/human-ledger.jsonl` (empty), `PLANNING.md` and `TECH-DEBT.md`.

## Project check

Write `.claude/check.json` with the command the project already uses to test. Run it
once on the starting commit: list the tests that already fail in
`.claude/check-known-failures.txt` and note them in `TECH-DEBT.md`, so the Stop hook
blocks only on new failures. If the tests only run in Docker, use
`["docker", "compose", "exec", "-T", "<service>", "python", "-m", "pytest", "-q"]`
and keep the containers up while you work.

## .gitignore

If the project ignores `.claude/` entirely, replace that line with
`**/.claude/settings.local.json` and `.claude/.check-state.json`, and add `_review/`,
`_audit/` and `.relay/`.

## Before the first session

- A local `.claude/settings.json` that is not tracked blocks the checkout: move its
  content (plugins, permissions) to `.claude/settings.local.json`.
- Plugins that bring their own process (for example `superpowers`) still load. They
  did not conflict with the flow in Betmaths, but they are not part of it.
- Check that `python tooling/human_ledger.py verify` prints `OK 0 entries`.
