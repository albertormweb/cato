# Cato-lite configuration

Every tuneable number lives here and only here. Values are starting guesses
unless a line says where they come from. Editing this file is expected;
editing `rules-hard.md` is a deliberate decision.

## Size

| Size | When | Before code | Checks |
|---|---|---|---|
| S | One file, no business logic, no schema or data change | at least one test | project check + `reviewer` |
| M | Anything that is neither S nor L | premises, open decisions, acceptance checks, approval | project check + `reviewer` + `auditor` |
| L | More than 3 modules, any schema or data migration, infrastructure, or anything listed under "Critical areas" | as M | as M |

New features are never S.

### Critical areas

Project-specific. List here what makes a change at least L in this project
(for example: permissions, money, personal data, writes to production data).

- <none yet>

## Limits

| Setting | Value |
|---|---|
| `reviewer` FAIL rounds before the human decides | 2 |
| `auditor` cycles on M | 1 |
| `auditor` cycles on L | 2 |
| Acceptance-gate FAIL rounds before the human decides | 2 |

Past a limit the task is `pending_human`; going further needs a human-ledger
entry.

## Keeping the auditor

The `auditor` exists because it caught defects no other control caught (Bench
A phase 1, held-out B6). It is a cost on every M and L task, so it has to keep
earning it. Every 10 M or L tasks, count the auditor findings that the project
check and `reviewer` had passed and that a human confirmed. If that count is
zero, propose retiring the auditor as a `PENDING_APPROVAL` item.
