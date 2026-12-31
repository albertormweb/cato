---
size: M
status: APPROVED (HL-45)
---

# 0014 — A security checklist that comes with Cato

## Problem

`reviewer` and `auditor` have no list of security failures to look for: `reviewer.md` names only secrets and personal data reaching logs, the
database or responses. And the list of a project's delicate code is easy to forget: "Critical areas" still says `<none yet>` in two
of the three projects that use Cato. A new web project should get both from Cato, without installing anything else.

## Goal

A project with Cato has the checklist from the first day. The two checkers read it only when a diff touches something delicate, and
the human is asked once what is delicate in that project.

## Scope

In: `.claude/security.md` (new, installed by `setup.sh` and `update.sh`), one instruction in `reviewer.md` and one in `auditor.md`,
one sentence in `flow.md` (section 2), `AGENTS.md` and its copies, `tooling/project_status.py` (the list of files that Cato ships),
documents, `CHANGELOG.md`, `benchmarks/security/`.
Out: new agents, `rules-hard.md`, new dependencies or scanners, a review of any project, a release of Cato.
It is built after spec 0013.

## The checklist

First rule: look for failures by reading the code and with read-only tools. Never attack a system: no exploit and no malformed
request to anything that is not the project's own copy on this computer (D2).

| Class | Severity by default | Class | Severity by default |
|---|---|---|---|
| Reading or changing another user's data (IDOR) | high | Cross-site scripting (XSS) | high |
| Login or permission check that can be skipped | high | Files reached or uploaded by a path the user controls | high |
| SQL injection | high | Unsafe deserialization | high |
| Command injection | high | JWT or SAML unsigned or weakly checked | high |
| Template injection (SSTI) | high | Requests forged from another site (CSRF) | medium |
| Requests to addresses the user controls (SSRF) | high | Permissions broader than needed (IAM) | medium |
| Credentials in the code | high | External entities in XML (XXE) | medium |

Each class carries a cue: what to look for in the code. The default is a starting point: the checker lowers or raises it and says why.

## Premises

| Claim | What the code shows | |
|---|---|---|
| A document in `docs/` reaches the projects | `setup.sh` copies `.claude/`, three tools and two templates, not `docs/` | false: the list goes in `.claude/` |
| A new file in `.claude/` is installed and updated without changing the scripts | `setup.sh` copies the folder; `tooling/project_update.py`, `Plan`, compares every shipped path; `FRAMEWORK` in `tooling/project_status.py` lists them by name | nuanced: the list needs the new name |
| `.claude/config.md` in Cato is only Cato's | `setup.sh` copies it to each project | false: Cato's own must stay `<none yet>` |
| A file in `.claude/` costs context in every session | Only what `CLAUDE.md` imports is loaded; the checklist would not be | false |
| The checkers never run code against a real system | `rules-hard.md` forbids production calls without approval; nothing forbids testing an attack on another system | nuanced: see D2 |
| The checkers find these failures better with a list | Nobody has measured it | open: `benchmarks/security/PROTOCOL.md` |

## Open decisions

- **D1. When the list is read.** (a) When the diff touches a critical area, or code that takes input from outside, checks who may do something, or
  handles credentials. (b) Only critical areas. (c) Always. Lean: (a): with (b) a project that has not filled in its areas is never
  checked; (c) costs in every review.
- **D2. How a failure may be confirmed.** (a) By reading, and with a normal test on the project's own local copy with invented data, for example asking as user A for
  something of user B; never on a real site, a shared environment or someone else's system. (b) By reading only, as in the original
  request. Lean: (a), because (b) also forbids the test that proves the correction works.
- **D3. A failure that cannot be confirmed that way.** (a) It is marked "unconfirmed, needs a manual test", keeps its severity and blocks by it until the
  code is corrected or the human accepts it in the ledger. (b) It is listed and does not block. Lean: (a).
- **D4. Who fills in the critical areas.** (a) On the first M or L task with `<none yet>`, the agent proposes a list from the code and asks once; "none" is a valid
  answer and is written. (b) Only a notice in the documents, as today. Lean: (a).

Decided by the human in HL-45: D2 (a) and D3 (a). D1 and D4 were part of the approved proposal: D1 (a) and D4 (a).

## Acceptance checks

1. `tooling/test_security_checklist.py`: a project created with the real `setup.sh` gets the checklist, with its first rule and every class, its own
   critical areas still empty, and checkers that point to it; `CLAUDE.md` does not import it. Expected failure until built.
2. `benchmarks/security/PROTOCOL.md`: reviewers with and without the list, on code with planted failures.
