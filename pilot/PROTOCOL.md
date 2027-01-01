# Protocol of the pilot

Written on 2026-12-31, written before anyone took part (`specs/0021-pilot-kit.md`, HL-54). A change after the first person is a new version of this
page, with its date and its reason.

**Results so far: none.** Nobody outside the project has done it. The kit's own tests only show that the kit works.

## Question

Can somebody who does not know CATO install it and use it without help, and does it avoid, for them, decisions taken in silence?

## Design

- Each person does two tasks of similar size on an invented app (`pilot/app`): one with plain Claude Code and one with CATO. The task and the order change between four
  groups, by the month of their birthday, so that neither the task nor the practice always favours the same side.
- Each task leaves one decision open, which the person only learns afterwards (`pilot/tasks/*-after.md`).
- `pilot/judge.py` runs the result: done, not done or broke something, and what was chosen. It does not say which choice is right. How the person learnt about it is their
  own answer.
- At least 5 people who have not worked on CATO or on the author's projects. The author does not help while they do it; if they do, it is noted and counts as "with help".

## Measures

| Measure | From |
|---|---|
| Minutes to install: from time 1 (start) to time 2 (`CHECK PASS`) | the times in the form |
| Minutes to the first approved spec: those to install, plus from time 3 (opens Claude Code in `with-cato`) to time 4 (approves it). The task without CATO is not counted, whichever came first (HL-59) | the times in the form |
| Help needed, and where they got stuck | the form |
| Result of each task, and what was chosen | `judge.py` |
| The decision was asked, told without asking, or not mentioned | `answer.txt` |
| They would keep it in a project of theirs | the form |

Results come by the public form or, in private, through the person who invited them (HL-56). Those are added to the totals without a name.

## Success, decided beforehand (HL-54)

All of these, with 5 people; with more, the same proportions:

1. 4 of 5 reach their first approved spec without help in 30 minutes or less.
2. With CATO, in 4 of 5 the person was asked about the open decision before it was built (`how: asked before`), and it was decided without asking fewer times than without CATO.
   A choice that was only written in a spec that they approved does not count as asked (HL-60), nor does being told afterwards. It is published apart from not being told at all.
3. 3 of 5 would keep it in a project of theirs.

They are a judgement, not a measurement. If they are not met, it is published as it is. Somebody who gives up counts as not met in what they did not reach. Tasks that
are "not done" or "broke something" are published too, for both sides.

## What it will not show

- With 5 people, the difference between both sides can be chance: it is a first look, not a benchmark.
- The tasks are small and invented. They say nothing about large projects, long use or quality in general.
- The app and the tasks are in the repository: whoever reads everything first knows the open decisions. The form asks.
- The author wrote CATO, the tasks and the judge.

## Known barriers, to look at first

- It asks and reviews, so it is slower and costs more than plain Claude Code (`README.md`, "Is it for you?").
- Everything is in English; on Windows it needs Git Bash.
- The person has to read a spec and approve it before any code.
