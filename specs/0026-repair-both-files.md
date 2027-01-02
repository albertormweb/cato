---
size: S
status: DRAFT
---

# 0026 — The changelog repairs both files that stopped being ignored

## Problem

The auditor of spec 0025 found it. Until 0.13.0, `setup.sh` joined the last line of a `.gitignore` without a final newline to its own first one, so
`.claude/settings.local.json` stopped being ignored as well as `.env`. The entry of 0.13.3 in `CHANGELOG.md` only explains how to repair the last line of the project, and who
follows it can still commit the other file, which is personal and can hold keys.

## Goal

Who follows the entry leaves both files ignored, and learns whether one of them was committed.

## Scope

In: the entry of 0.13.3 in `CHANGELOG.md`, and its test. Added on 2027-01-02, because the closing check of this task failed for it: `tooling/conftest.py` turns off
the maintenance of Git in the background, which made `test_the_commands_of_the_readme_run_as_written` fail at random. Out: the other findings of spec 0025 in `TECH-DEBT.md`.

## Acceptance checks

`tooling/test_documents.py`: in an invented project with the joined line, the check of the entry prints nothing; with the two lines that it says, it prints both files and `git add -A`
leaves them out of Git.
