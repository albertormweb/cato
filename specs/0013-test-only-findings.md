---
size: M
status: APPROVED (HL-45)
---

# 0013 — On size L, a low finding that only improves a test does not cost another round

## Problem

On size L a low finding blocks unless it is text-only (spec 0008). In Radar Canarias and Once Mítico, up to
2026-12-30, 48 checks blocked with low findings only. Read one by one, from the reports:

| What had to be corrected | Checks |
|---|---|
| The product or its data (a lost key on a double tap, limits exceeded by simultaneous sends, wrong years) | 21 |
| Only a test: the code was right | 17 |
| Only a text: five that spec 0008 already covers, and a deployment record | 6 |
| A step of a deployment plan | 3 |
| A text about personal data | 1 |

The 17 cost a reviewer round each and changed no product. Twelve of them are in one spec (0014 of Once Mítico, 29 rounds).

## Goal

On L, a low finding whose correction changes only tests is still corrected, but does not cause a FAIL or a REJECT. A low finding
about the product or its data blocks as today. S and M do not change.

## Scope

In: `.claude/config.md` ("Severity"), `.claude/agents/reviewer.md`, `.claude/agents/auditor.md`, `.claude/flow.md` (sections 4
and 5), `AGENTS.md` and its copies, the documents that state the rule, `CHANGELOG.md`, `benchmarks/test-only/`.
Out: the severity levels, the limits of rounds, `rules-hard.md`, any script, the projects, a release of Cato.

## Premises

| Claim | What the code or the records show | |
|---|---|---|
| On L a low finding blocks unless it is text-only | `.claude/config.md:27`, `.claude/agents/reviewer.md:29` | confirmed |
| A finding that needs a test changed is never text-only | `.claude/config.md`, "Text-only findings": "or if code or a test must change too" | confirmed |
| Most rounds blocked by low findings are not worth it | 21 of 48 found something wrong in the product or its data | false: see D1 |
| Test-only blocks go on after spec 0008 | 12 of the 48 have a `text-only=<n>`, so they are later; 3 of the 12 are test-only | nuanced: expect about a quarter of these rounds saved, not most |
| A test that lets a wrong core behaviour through is not low | `.claude/config.md`, "Severity": medium | confirmed |
| The auditor always runs after the reviewer on L, so it can check a corrected test | `.claude/flow.md`, section 4 | confirmed |

The classification is the writer's, from the reports, not repeated by anyone else.

## Open decisions

- **D1. Which low findings stop blocking on L.** (a) Only the test-only ones, still corrected. (b) All, sent to `TECH-DEBT.md` as on S
  and M, except privacy, money and security. (c) None. Lean: (a). With (b), most of the 21 findings about the product would
  have been published uncorrected.
- **D2. Test-only findings that still block.** (a) Those where the missing or weak test covers privacy, money, security or loss of data, and
  any case where the checker is not sure. (b) None. Lean: (a).
- **D3. Who checks the corrected test.** (a) The finding names the wrong version that passes today; the writer corrects the test, and
  the `auditor` tries that wrong version in a scratch copy and must see the test fail. They are counted (`test-only=<n>`) and
  copied from the log like the text-only ones. (b) Nobody. Lean: (a).

If correcting the test shows that the product is wrong, the correction is not test-only: it goes back to the `reviewer`.

Decided by the human in HL-45: D1 (a). D2 and D3 were part of the approved proposal: D2 (a) and D3 (a).

## Acceptance checks

1. `tooling/test_test_only_findings.py`: the definition is in `config.md` only, and both checkers, the flow and `AGENTS.md` apply it.
   Expected failure until built.
2. `benchmarks/test-only/PROTOCOL.md`: three fresh agents say which findings block on L. With today's rules it fails, because every test-only one blocks.
