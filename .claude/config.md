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
and test-only ones (below).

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
- is shown to users in the product: a page, an email, an error, its help (a
  changelog is not);
- concerns privacy, law or security;
- is a rule, a setting or a value that the project or an agent follows;
- records or changes a human decision, or is a part of the spec that the approval
  rests on: goal, scope, decisions, acceptance checks, or a premise that would
  have changed the decision;

or if code or a test must change too, or might have to. If the checker is not sure,
it is not text-only.

On L they do not block, but none may be left uncorrected. On S and M they are low
findings like any other. On L:

1. The `reviewer` and the `auditor` mark each one and write `text-only=<n>` in the
   HANDOFF `summary`, in every round, also when it is 0. A HANDOFF without the
   number is sent back, and the corrected one takes its place in the log.
2. The writer corrects them all before the `auditor` runs, and copies into its task,
   word for word from the log, those of every HANDOFF of the same spec, `reviewer` or
   `auditor`, after its last `auditor` APPROVE (all of them if there is none), grouped
   by HANDOFF. One repeated in two rounds is copied twice.
3. For each of those HANDOFFs in `memory/agent-log.md`, the `auditor` compares its
   `text-only=<n>` with the findings listed for it, and checks each correction in the
   files. Without that number, it uses `low=<n>`: every low finding of that HANDOFF
   must be listed and corrected. With neither, it blocks. One missing from the list or
   not corrected blocks: REJECT. If a text cannot be recovered, only a human-ledger
   entry accepts its absence.
4. Those that the `auditor` finds itself do not block. If it approves, the writer
   corrects them afterwards and the closing message lists them as not checked again.
   If it rejects, step 2 covers them.

A correction of a text-only finding that changes anything but the wording needs the `reviewer` again, and
the `auditor` after it.

Origin: in two projects, up to 2026-12-25, 5 of the 15 checks that blocked an L
task with low findings only were about a text (`specs/0008-text-only-findings.md`
in Cato).

### Test-only findings

A low finding is test-only when the product is right and only tests change to correct it.
It names the wrong version of the code that passes today, or how the test fails with
right code. It is not test-only if the test covers privacy, money, security or loss of data,
or if the product, its data or a step that someone runs must change too, or might have to.
If the checker is not sure, it is not test-only.

On L they do not block, but none may be left uncorrected: the four steps of "Text-only
findings" apply to them too, with their own number, `test-only=<n>`; a HANDOFF without it is
treated in step 3 like one without `text-only=<n>`. To check a correction, the `auditor` puts
the named wrong version in a scratch copy and must see the corrected test fail; if the
finding is a test that fails with right code, it checks that the cause is gone, not that one
run passes. If anything but tests has to change, it goes back to the `reviewer`, and to the
`auditor` after it, also when the `auditor` had approved.
On S and M they are low findings like any other.

Origin: in two projects, up to 2026-12-30, 17 of the 48 checks that blocked an L task with
low findings only were about a test (`specs/0013-test-only-findings.md` in Cato).

### Security findings

Nobody attacks a system to check a finding. The `reviewer` and the `auditor` confirm it by
reading the code, or with an ordinary test on the project's own copy on this computer, with invented
data: for example, as user A, ask for something of user B, or send a quote or a tag and see
whether it is rejected. Never against a real site, a shared environment or somebody else's
system, not even once.

A high or medium one that cannot be confirmed that way is reported as "unconfirmed, needs a
manual test", with the reason. It blocks like any other until the code is corrected or the
human accepts it in the ledger. Only the human does the manual test.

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
