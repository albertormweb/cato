---
size: M
status: APPROVED (HL-41)
---

# 0012 — The low findings of the release notice

## Problem

The checks of spec 0011 left seven low findings (`TECH-DEBT.md`). The human asked to fix them before the next version of Cato
(HL-40). The one that matters most: a false notice teaches people to ignore the true ones.

## Goal

The notice does not count what a version already contains, nor tests wherever they are, and says so when `releases` names a
file that does not exist.

## Scope

In: `release_notice` in `tooling/check.py`, `tooling/test_releases.py`, `README.md`, `tooling/README.md`, `docs/ADOPT.md`,
two paths in spec 0011, `CHANGELOG.md`, state documents.
Out: the rule in `.claude/flow.md`, the projects, a release of Cato.

## Premises

| Claim | What the code shows | |
|---|---|---|
| Only tags merged into the publishing branch are left out | `tooling/check.py`, `release_notice`: `git tag --merged` | confirmed |
| Leaving out every version tag solves the squash case too | A squash makes a new commit that no tag contains; Git does not relate the two | false: see D1 |
| Tests are left out only in the top-level `tests/` | `NOT_APPLICATION` in `tooling/check.py` | confirmed |
| Git can put `v1.0-rc1` before `v1.0` | `versionsort.suffix`, in Git since 2.12 | confirmed |
| A `releases` without `version_file` is accepted | `release_notice` reads only `branch` and `not_application` | confirmed |

## Open decisions

- **D1. A tag that is not in the publishing branch.** (a) Its commits count as versioned, on whatever branch the tag is; a
  squash of a tagged branch stays as a documented limit, because `flow.md` already says to tag the published commit; (b)
  guess the squash case by comparing contents. Lean: (a).
- **D2. What a test is.** (a) Folders `tests`, `test` and `__tests__` anywhere, and the usual file names (`test_*.py`, `*_test.py`,
  `*.test.*`, `*.spec.*`); (b) only document how to add patterns. Lean: (a), with the patterns documented too.
- **D3. `version_file`.** (a) Missing, or not a file: the notice says that `releases` cannot be used; (b) only document that it
  is not checked. Lean: (a).

Decided by the human in HL-41: D1 (a), D2 (a) and D3 (a).

## Acceptance checks

`tooling/test_releases.py`, new cases, which failed before the change:

1. A commit on the publishing branch that is in a version tag of another branch gives no notice, and a later one does.
2. Tests in other folders, or with the usual names, do not count; `app/latest_news.py` and `app/contest/a.py` do.
3. `version_file` missing, not a text or not a file is said, and the check does not fail.
4. With `v1.1-rc1` and `v1.1`, the notice says "since v1.1".

And cases that pass already, for the four changes that survived the tests of 0011: each of the four must now make one fail
(tried by hand, except leaving out `--no-merges` if no case can tell it apart).
