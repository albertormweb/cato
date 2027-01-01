---
size: M
status: APPROVED (HL-54)
---

# 0021 — A kit so that someone else can try Cato and we learn from it

## Problem

Only its author has used Cato. The README asks others to say where they got stuck, but nothing tells them what to try, how long it takes or what to send
back, and there is no agreed result that would show that it works for them.

## Goal

A person who does not know Cato can install it, do the same kind of small task with and without it, and return comparable results, without help
from the author. What counts as success is written before anyone starts. This version prepares the trial; it does not run it, and it does not claim any result.

## Premises

| Claim | What is known on 2026-12-31 | |
|---|---|---|
| Installing is the barrier | From the public copy, `setup.sh` took 0.15 s and the check ran at once, on the author's Mac with Python and Git already there | false on that machine; unknown on others |
| We know the time to the first task | Nobody has measured it | false |
| There is a small project to try it on | `docs/FIRST-PROJECT.md` starts from the reader's own idea; the benchmark tasks need two private projects | false |
| The cost can be said beforehand | In six repositories, `reviewer` and `auditor` were a third of the API-equivalent cost: about 50% on top of the main session. The extra work of the main session is unknown | nuanced: the kit has to say it |
| The author can judge the results | They also wrote Cato, its criteria and its tests | false: the results are judged by a script fixed beforehand |

## Open decisions

- **D1. What each person does.** (a) Two small tasks of the same difficulty on an invented app, one without Cato and one with it, with the order swapped for half of
  them. (b) Only with Cato, on their own project. Lean: (a), and (b) as an optional second part, because (a) can be compared and (b) is the real use.
- **D2. What counts as success**, with at least 5 people outside the author's projects: 4 of 5 reach their first approved spec without help in 30 minutes or less;
  with Cato, no hidden decision is guessed in silence in 4 of 5, and it happens less than without it; 3 of 5 would keep it in a project of theirs. Below that,
  it is published as it is. Lean: these figures; they are a judgement, not a measurement.
- **D3. How results come back.** (a) A form for GitHub issues, public, that warns not to paste private code, and the option of sending the same text to
  the author in private. (b) A service. Lean: (a). HL-56: in private means to the person who invited them; no address is published.
- **D4. The language of the kit.** (a) English, like the repository. (b) English and Spanish. Lean: (a).

## Scope

- `pilot/README.md`, for the person who tries it: one page, with time, cost and what is sent. `pilot/PROTOCOL.md`: tasks, order, measures and success criteria.
- `pilot/app/`: an invented app with no dependencies and its tests. `pilot/tasks/`: two tasks, each with one decision that the text leaves open.
- `pilot/judge.py`: looks at a finished folder and says which behaviour it has and whether the decision was asked, assumed in writing or guessed in silence.
- `.github/ISSUE_TEMPLATE/pilot.yml`: the form. README: one link.
- Out: finding people, contacting anyone, publishing, any telemetry, and any claim that external validation is done.

## Acceptance checks

`tooling/test_pilot.py`, committed as expected failures: the commands of the guide work as they are written; the judge tells apart an untouched app, a right
solution, one that guessed in silence and one that broke something else; and the text says that no external result exists.
