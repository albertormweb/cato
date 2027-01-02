---
size: M
status: APPROVED (HL-62)
---

# 0024 — A stranger can understand, try and check Cato from the repository alone

Version 0.13.3. Touches `README.md`, `docs/`, `tooling/README.md` and a test of the documents. No change in what projects receive.

## Problem

- The README has 171 lines and does not say how to verify a task, see costs or update several projects. Its evidence mixes versions 0.5, 0.6 and 0.13.0.
- A clean clone of the public repository does not hold the commits that the reports of 0.13.0 name: it was published in one commit to keep private data out (HL-61).

## Premises

Checked on 2027-01-01 on a clean clone of the public repository.

| Claim | What the clone shows | |
|---|---|---|
| The reports cannot be checked | Of 86, 50 name two commits that are there. The 30 of specs 0015 to 0021 name none that is | nuanced |
| `--close` works for a stranger | No: the human ledger is private and those commits are missing. It says so | false |
| The missing commits could be published | Their history has the private data that HL-61 took out. Rewriting them would give other commits, not the ones that were reviewed | false |
| Nothing of 0.13.0 can be checked then | Its acceptance tests can: they must fail on the code of 0.9.0 and pass on 0.13.0. That needs no report | false |
| The documents have broken links | None | false |

## Open decisions

- **D1. Reproducibility.** (a) `docs/EVIDENCE.md` says what a stranger can check, with the commands; what rests on the author's word; and what nobody can check any more. From 0.13.1 on, the commits
  are written without private data, so that they can be published as they are, with the ones that the reports name. (b) Publish cleaned copies of the old commits: they would not be the reviewed ones. Lean: (a).
- **D2. README.** (a) Rewritten around the eleven questions of the human's request, shorter than now, with one diagram; details move to the documents that already exist. (b) Sections added to the current one. Lean: (a).

## Scope

Out: new results, new benchmarks, promises about outcomes, and publishing anything.

## Acceptance checks

`tooling/test_documents.py`: every internal link and every path named in the README exists; the commands of the README run on an invented project; the README names the version that is published. By hand, on
a clean clone: install, update from 0.9.0, and the commands of `docs/EVIDENCE.md`.
