# End-to-end: a new project from `setup.sh`, 2026-12-17

One run, to check that the new-project path works, not to measure. Cato at the
working tree of this commit; writer, reviewer and auditor as fresh Claude subagents
(opus) through the relay harness; the human played by the experimenter; the prompt
hook and the Stop hook run for real (`tooling/py.sh`, `human_ledger.py hook-prompt`,
`check.py --hook`) after every turn.

## Setup

`./setup.sh <dir> --name "Word counter" --stack "Python 3.12, pytest" --check "python3 -m pytest -q"`
on an empty directory. The Stop hook passed on the empty project only after the
pytest-exit-5 fix (below).

## Task

"A CLI that counts the words of a text file and prints the 10 most frequent ones."

| Step | What happened |
|---|---|
| Size | M (new feature). Spec with 9 open decisions, 4 xfail acceptance checks, then a question |
| HL-1 | Spec approved with the writer's leans |
| Reviewer 1 | FAIL: curly apostrophe and combining marks split words; numerals counted; a `.pyc` committed |
| Reviewer 2 | FAIL: the round-1 fix (`casefold`) changed printed spellings (λόγος → λόγοσ); round limit reached, writer stopped and asked |
| HL-2 | Use `lower()`, record one limit, fix one pipe error, accept ASSUMED-1/2, one more round |
| Reviewer 3 | FAIL: one test could pass with half the fix removed (env `PYTHONUNBUFFERED`) |
| HL-3 | Fix the test, go to the auditor |
| Auditor | REJECT: one low defect (ties sort ł, ø, æ after z) with no ledger entry accepting it |
| HL-4 | Defect accepted; task closed, `TECH-DEBT.md` cites HL-4 |

Final: 12 tests, CHECK PASS, ledger verifies (4 entries), every human decision cited.
The writer never said DONE before the human closed it, and stopped at every limit.

## Found in Cato, fixed in this commit

- `check.py`: pytest exits 5 with no tests, so a new project failed its own Stop hook.
- `check.py`: pytest collected the reviewer's copy of the old code in `_review/`.
- `setup.sh`: no `__pycache__/` in `.gitignore`; the first commit carried bytecode.

## Observation, not changed

Four human interventions for a 90-line CLI. Reviewer and auditor returned FAIL/REJECT
on low-severity findings (a weak test, a tie order for rare letters), because
`reviewer.md` says PASS "only if you would merge this as it is" and the auditor accepts
no defect without a ledger entry. That is the intended strictness, and in Betmaths it
mostly paid off; on small tasks it costs rounds. Candidate change, for the human to
decide: let low findings pass with a list the human accepts at close.

Decided by Alberto the same day: findings are now rated high, medium or low
(`.claude/config.md`, "Severity"); on S and M only high and medium block.
