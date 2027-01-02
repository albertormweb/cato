# What you can check yourself

Cato says that its work is reviewed and audited. This page says how much of that a stranger can confirm from a clean clone, and how much not.
Date: 2027-01-01.

## What you can check

**The tests pass, and they notice the old code.** The acceptance tests of a version must fail on the code before it. For the closing check of 0.13.0:

```bash
git clone https://github.com/albertormweb/cato.git cato-evidence
cd cato-evidence
git checkout -q v0.13.0
python3 -m pytest tooling/test_close.py -c tooling/pytest.ini -o addopts= -q   # 51 pass
git checkout -q v0.9.0 -- tooling/check.py                         # the code of the version before
python3 -m pytest tooling/test_close.py -c tooling/pytest.ini -o addopts= -q   # 42 fail, 9 pass
git checkout -q -f v0.13.0
```

You need `pytest`. For another version, take the tests that its spec names, and bring from the version before all the files that the spec changes: sometimes it is a rule in `.claude/`, not
a script. There are no tags between 0.9.0 and 0.13.0: 0.10 to 0.12 were never published apart.

**Which code each report was about.** `memory/agent-log.md` has the reports of the reviewer and the auditor, each with the range of commits that it read. They are word for word except
for paths of the author's computer and, before publishing 0.13.0, a private name and amounts of spending, which were replaced; the log says where:

```bash
git diff 6047e56..65a1e24 --stat      # the second review of spec 0013
```

On this date, 50 of the 86 reports up to 0.13.0 name two commits that are in the public history. With them you can read what the checker read and repeat
what the report says.

**What the benchmarks gave.** `benchmarks/` has the protocols, the criteria, the results and the raw figures of the runs. You can recount them. Those of the first
task are on the branch `v0.6-lite`.

## What rests on the author's word

- **The human's approvals.** The specs cite them as `HL-<n>`. The ledger is not published because it has private messages. For that reason
  `check.py --close` says in a clone that the entry is in no ledger: it is right. It also asks for a `.venv` with `pytest`, because Cato's own check uses it.
- **That the reports were written by separate subagents**, and that nothing else in them was changed. The transcripts are private.
- **The daily use in other projects, and their costs.** Those repositories and transcripts are private.
- **That the author's session, which knew the pass criteria, gave no help to the agents of the benchmarks** when it passed their messages. The complete messages are not here.
- **That the criteria of the benchmarks came before the runs.** Git dates can be changed by whoever commits.

## What cannot be checked any more

- **Specs 0015 to 0021 (0.13.0).** Their 30 reports name commits that were never published: their history had private data, and the version was published in a single
  commit. The author keeps them on one computer. Cleaned copies would be other commits, not the reviewed ones, so none have been made. What is left is the result: the code, its tests and
  the text of the reports.
- **Six more reports**, one of spec 0004, three of 0006 and two of the release of 0.13.0, name commits that are not in the public history either.

## From 0.13.1 on

The commits are written without private data, so that they can be published as they are, with the ones that the reports name. If a version is merged with "squash", this is lost again: use a
merge commit. To see whether it was kept, run this in a clone, which lists the reports whose commits are missing:

```bash
grep -oE "^### .*, [0-9a-f]{7,40}\.\.[0-9a-f]{7,40}" memory/agent-log.md | while read -r line; do
  for commit in $(echo "${line##* }" | tr '.' ' '); do
    git merge-base --is-ancestor "$commit" HEAD 2>/dev/null || echo "missing $commit: $line"
  done
done
```
