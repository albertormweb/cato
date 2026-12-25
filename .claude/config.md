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

## Severity

Every `reviewer` finding and `auditor` defect carries one of these. On S and M,
only high and medium block the task; on L, low ones block too, except the text-only
ones (below).

| Severity | When |
|---|---|
| high | The spec's goal is not met, a wrong result in normal use, data loss, a security or privacy leak |
| medium | A wrong result or a crash on a realistic input; a test that would pass a wrong implementation of the core behaviour; a human-ledger decision not applied |
| low | Rare inputs, cosmetics, docs, a weak test on a secondary path, a performance cost the spec did not bound |

Low findings on S and M do not block and need no acceptance to close: the
writer copies them to `TECH-DEBT.md` under the spec's number, unaccepted, and
lists them in the closing message so the human can ask for any of them.
Severity comes from the reviewer or auditor, never from the writer.

Origin: in the end-to-end test of a new project (2026-12-17), low findings
alone cost three reviewer rounds and an auditor REJECT on a 90-line CLI.

### Text-only findings

A low finding is text-only when all it takes to correct it is to reword an
explanation: in a spec, a plan, a changelog, a comment or an internal document.
It is not text-only if the text:

- is a command or a step that someone will run or follow;
- is seen by a user of the product;
- concerns privacy, law or security;
- is a rule, a setting or a value that the project or an agent follows;
- records or changes a human decision;

or if code or a test must change too, or might have to. If the checker is not sure,
it is not text-only.

The checker marks each one "text-only" in its report. On L they do not block, but
the writer corrects every one before closing. The `auditor` checks the correction
of the `reviewer`'s. Those the `auditor` finds are corrected after its APPROVE and
listed in the closing message as corrected and not checked again. A correction that
changes anything else goes back to the `reviewer`. On S and M they are low findings
like any other.

Origin: in two projects, up to 2026-12-25, 5 of the 15 checks that blocked an L
task with low findings only were clearly about a text, and probably a sixth (`specs/0008-text-only-findings.md` in Cato).

## Limits

| Setting | Value |
|---|---|
| `reviewer` FAIL rounds before the human decides | 2 |
| `auditor` cycles on M | 1 |
| `auditor` cycles on L | 2 |

Past a limit the task is `pending_human`; going further needs a human-ledger
entry.

## Keeping the auditor

The `auditor` exists because it caught defects no other control caught (Bench
A phase 1, held-out B6). It is a cost on every M and L task, so it has to keep
earning it. Every 10 M or L tasks, count the auditor findings that the project
check and `reviewer` had passed and that a human confirmed. If that count is
zero, propose retiring the auditor as a `PENDING_APPROVAL` item.
