---
size: M
status: APPROVED (HL-3)
---

# 0003 — Adopt a project with a manifest

Phase 1 of `docs/ROADMAP-CATO-UPDATES.md`, plus the seven low findings of spec 0002.
Size M: `update.sh` and one or two scripts; a new file in projects, but no migration and
nothing under "Critical areas".

## Problem

Nothing in a project records which Cato it was installed from. `--status` works it out
again every time from Cato's history, so a later update has no fixed base to compare
with. The status report also says "nothing to decide" in cases where Cato may not be
working (`TECH-DEBT.md`, "Spec 0002").

## Goal

`./update.sh <project> --adopt` records the installed base in one file and changes
nothing else. Adopting again changes nothing. The seven findings are fixed.

## Scope

In: `--adopt`, the manifest, its row in `--status`, the seven fixes, tests on synthetic
projects, a trial on a temporary clone of Betmaths.

Out: adopting any real project, updating files, rollback, batch mode, a manifest written
by `setup.sh`, any commit in a project.

## Premises

Checked on 2026-12-23 at Cato `10c9ebf`.

| Claim (spec or docs) | What the code shows (`path:line`) | confirmed / false / nuanced |
|---|---|---|
| A project does not record its base | `setup.sh:89` copies only `.framework-version`, which several commits share | confirmed |
| The base can be named by a commit | `find_reference` (`tooling/project_status.py`) returns the first commit with that content; later commits do not move it | confirmed |
| Betmaths can be adopted now | `--status` on it: verified, exit 0 | confirmed |
| No file is called `.cato-manifest.json` yet | Not in Cato nor in the Betmaths checkout | confirmed |
| Every supported version adds the same lines to `.gitattributes` and `.gitignore` | `setup.sh:97-99`; same text at `b0468ab` (0.7) | confirmed |
| A missing import is only a note | `compare` reports `CLAUDE.md` as `shared`, which never sets exit 1 | confirmed |

## The manifest

`.cato-manifest.json`, in the project's root, meant to be committed with the project:

- `manifest`: format number, 1.
- `version` and `reference`: the declared version and the full Cato commit.
- `framework`: path and SHA-256 of each file **as Cato shipped it**, with LF endings, so
  Windows and macOS produce the same manifest.
- `shared`: the paths Cato must never replace whole.
- `template`: the optional ADR template, `present` or `absent`.

It holds no dates, absolute paths, or project files. It says what was installed, not
what the project looks like today, so later changes in the project do not alter it.

`--status` adds one row for it: `matching`; or `uncertain` with exit 1 if it is invalid,
a link, or describes another installation. A project without one has no row.

Once adopted, the commit the manifest names is the reference, if it is in Cato's history,
declares the project's version and has the recorded hashes. Otherwise the reference is
worked out as before and the manifest does not fit.

## Decided by the human (HL-2)

- The manifest lives in the project and is committed with it.
- Only projects with verified origin are adopted.
- `CLAUDE.md` without Cato's imports, and `.gitignore` or `.gitattributes` without
  Cato's lines, give exit 1.

## Open decisions

Decided by the human in HL-3: option (a) in both.

1. **A verified project that still has something to decide** (for example, `CLAUDE.md`
   without the imports). (a) Refuse until `--status` gives 0. (b) Adopt it anyway.
   Lean: (a). The record should start from an installation that works.
2. **A manifest that says something else**, for example after an upgrade by hand.
   (a) Refuse, exit 1, and never overwrite it; the human removes it to adopt again.
   (b) Replace it. Lean: (a) until phase 2 can update it safely.

Exit codes are those of `--status`; `4` also covers a manifest that cannot be written.

## Acceptance checks

`tooling/test_project_adopt.py`, through `update.sh`, written first and committed as
expected failures:

- adopting adds only the manifest, with the right content and nothing private; adopting
  again, also after Cato has new commits, leaves the project identical;
- CRLF projects give the same hashes;
- modified, incomplete, unknown-version and import-less projects are refused untouched;
- a different, invalid or linked manifest is never overwritten or written through;
- `--status` sees later changes, and a manifest left behind by an upgrade by hand;
- a project that cannot be written; `--status` and `--adopt` together refused;
- one check for each of the seven findings. The one on local settings passes already:
  it covers behaviour that had no test.

After the build: adoption twice on a temporary clone of Betmaths, never on the checkout.
