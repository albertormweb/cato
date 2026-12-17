# CLAUDE.md

Configuration entrypoint for Claude Code on this project. Imports the rest via `@`.
Don't duplicate here anything that lives in the imported files.

@.claude/flow.md
@.claude/rules-hard.md
@.claude/config.md

## Project

- Name: <PROJECT_NAME>
- Stack: <STACK>
- Check command: `.claude/check.json`, run by `tooling/check.py`

## Where to look

- Requirements per feature → `specs/` (template: `specs/TEMPLATE.md`)
- Current state and anything at `PENDING_APPROVAL` → `PLANNING.md`
- Closed decisions → `memory/adr/`
- Choices taken without a human decision → `memory/decisions.md`
- Human decisions → `memory/human-ledger.jsonl` (written by hooks, never by agents)
- Subagent reports, verbatim → `memory/agent-log.md`
- Known technical debt → `TECH-DEBT.md`

Don't read anything outside this list unless the specific task requires it.
