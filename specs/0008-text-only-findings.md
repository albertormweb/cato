---
size: M
status: APPROVED (HL-28)
---

# 0008 — On size L, a low finding about text alone does not cost another round

## Problem

On size L every finding blocks. In Radar Canarias and Once Mítico, up to 2026-12-25, 15 checks
blocked with low findings only: 12 `reviewer` FAILs and 3 `auditor` REJECTs. Read one by one, 9
were worth the round (7 about code that misbehaved or could never work, one about a test, one a
decision for the human). In the other 6 the correction was only to a document: a sentence of a plan, of a
changelog, of a record or of a spec. (Corrected in the review: the record is not text-only by the rule
below, since its correction changed commands. The number is 5, not 6.) At least three times the human had to be asked because of them.

On S and M the rule works: no low finding in a diff was found to escape as a real bug, and in
Betmaths rounds per task went from 1.33 to 1.27.

## Goal

On L, a low finding that only corrects explanatory text is still corrected, but does not cause a FAIL or
a REJECT. Every other finding on L blocks as today. S and M do not change.

## Scope

In: `.claude/config.md` ("Severity"), `.claude/agents/reviewer.md`, `.claude/agents/auditor.md`,
`.claude/flow.md` (section 4), and the documents that state the rule (`AGENTS.md` and its copies if
needed, `README.md`, `DESIGN.md`, `docs/CONCEPTS.md`, `docs/VALIDATION.md`, `PLANNING.md`,
`CHANGELOG.md`).
Out: the severity levels, the limits of rounds, `rules-hard.md`, the HANDOFF format, any script, and
updating the three projects.

## Premises

| Claim | What the code or the records show | |
|---|---|---|
| On L every finding blocks, text included | `.claude/config.md:27`, `.claude/agents/reviewer.md:26`, `.claude/agents/auditor.md:25` | confirmed |
| 15 checks blocked with low findings only | Agent logs of both projects (`develop` at bde7c12, `main` at 15d1396): Radar 0001, 0002, 0004 (three), 0006 (two); Once Mítico 0004, 0008 (four), and the auditor in 0001, 0010, 0011 | confirmed |
| 6 of them were about text alone | The writer's reading of the reports. Five are clear from the report and the correcting diff. The sixth (the 3.5.2 deployment record) is a change of documents only, but its report does not say what the findings were | nuanced |
| The auditor always runs after the reviewer on L, so it can check a corrected text | `.claude/flow.md`, section 4 | confirmed |
| The auditor may be told what to check | `.claude/flow.md`: "Never your summary or a HANDOFF". Naming the findings needs a change of that sentence | false today |
| Severity comes from the checker, never from the writer | `.claude/config.md:38` | confirmed; the same must hold for "text-only" |

## Open decisions

**D1. Which texts still block.** Options: (a) a text blocks if someone will run it or follow it as a step, a
user of the product sees it, it concerns privacy, law or security, it is a rule or value that the
project or an agent follows, or it records or changes a human decision; (b) only code and tests block, and no
text does. Lean: (a). With (b), a wrong command in a deployment plan would pass.

**D2. A text-only finding of the auditor**, the last check. Options: (a) APPROVE; the writer corrects it and
the closing message lists it as corrected and not checked again; (b) REJECT, as today. Lean: (a).

**D3. How the auditor learns what was corrected.** Options: (a) its task copies the reviewer's text-only
findings word for word, as things to check and not as evidence; (b) it reads the agent log. Lean: (a),
because it keeps the auditor away from the rest of the writer's and reviewer's reasoning.

Decided by the human in HL-28: the spec, D1 (a) and D2 (a). D3 was not put to the human as a question;
it follows the lean, in `memory/decisions.md`.

Decided by the human in HL-29, after the first review: D3 (a), with a count. The reviewer writes how many
text-only findings there are, the auditor compares, and one missing or uncorrected means REJECT. After the second review (HL-30), the
count covers every earlier check of the spec, not only the last one. Also,
"a user of the product sees it" in D1 does not include a changelog.

In every case: when the checker is not sure that a finding is text-only, it blocks.

## Acceptance checks

1. `tooling/test_text_only_findings.py`: the definition is in `config.md` only, both checkers and the flow
   point to it, and no document still says that on L every finding blocks. Expected failure until built.
2. `benchmarks/text-only/PROTOCOL.md`: three fresh agents, given only the rules and 20 findings (14 real
   and 6 invented as traps), say which block on L. None of the 15 that must block may be let through, in any
   run, and at least 4 of the 5 real text-only ones must be let through in each run. With today's rules it
   fails, because all 20 block.
