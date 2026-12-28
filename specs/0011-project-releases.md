---
size: M
status: APPROVED (HL-39)
---

# 0011 — Projects that use Cato version what they publish

## Problem

Cato versions itself, but its rules ask nothing of the kind of the projects. In Betmaths, 152 commits (44 of them, merges
aside, change the application) reached `master` after v2.0 with no number, notes or tag, and the landing and the API showed different
numbers. No step of the flow looks at it, so nobody noticed.

## Goal

When a change of the application is published, it has a number, an entry in `CHANGELOG.md` and a tag. If that is
forgotten, the next task says so. A project can declare that it has no versions, and no update of Cato undoes
what a project has set.

## Scope

In: `.claude/flow.md` (a new section 6), `tooling/check.py` (the notice), `AGENTS.md`, `docs/FIRST-PROJECT.md`,
`docs/ADOPT.md` and the documents that describe the flow, ADR 0002, tests, `CHANGELOG.md`, state documents.
Out: the projects themselves (each one declares its own when it updates), deciding the number automatically, creating tags
from a script, Cato's own releases, publishing the Cato version that brings this.

## Premises

Checked on 2026-12-28. The projects were only read.

| Claim | What the code shows | |
|---|---|---|
| Betmaths has 152 commits since v2.0 without a version | `git rev-list --count v2.0..origin/master` at `338b9a8`: 152; 110 without merges, 44 of those touch the application | confirmed |
| Its number differs by place | `src/beteando/web/public_router.py:23` says v2.0; `src/beteando/api/main.py:354` and `pyproject.toml:7` say 0.1.0 | confirmed |
| It is only Betmaths | Radar Canarias: `app/main.py:78` says 3.5.4 and `pyproject.toml:3` says 2.3.4. Once Mítico: live, 0.1.0 and no tags | false: all three have some of it |
| No rule of Cato mentions it | `.claude/flow.md` ends at "Close"; no `.claude/` file asks for a version of the project | confirmed |
| `update.sh` respects what a project put in `config.md` | `tooling/project_update.py`, `compare`: if the project and Cato both changed it, it stops and is settled by hand (Radar, twice this month) | nuanced: nothing is lost, but every later change by Cato stops the update again |
| `.claude/check.json` belongs to the project | `tooling/project_status.py:39` (`PROJECT`); the updater never writes it, and `load_config` in `tooling/check.py` accepts other keys | confirmed |
| The tag goes on the merge commit of the branch that publishes | Betmaths, yes. Radar tags the commit it deploys, on `develop`, and `master` receives it afterwards | nuanced: "the published commit" fits both |
| The writer and the `reviewer` see what the check prints | `reviewer.md`, step 2: runs it and reports what it printed. The Stop hook shows nothing when the check passes | nuanced: only when run by hand |
| A list of paths is enough to tell the application apart | Radar since v3.5.4: the only commit that counts holds deployment scripts, `scripts/despliegue/` | nuanced: a project needs to add its own |

## Open decisions

- **D1. Where a project keeps its details.** (a) `.claude/config.md`, section "Releases"; (b) `.claude/check.json`, key
  `releases`. Lean: (b). `config.md` is shared, so filling that section would make every later change by Cato stop in
  that project; `check.json` is the project's and is never touched. It also costs no words in each session, and the
  notice of D3 reads it without parsing prose.
- **D2. Projects that publish nothing, or that have Cato and no such setting.** (a) `false` means no versions and nothing is asked;
  if the setting is missing, the agent asks once, before the first merge that would publish a change of the
  application, and writes the answer; (b) missing means no versions; (c) missing means versions are required.
  Lean: (a). With (b) the projects with this problem keep it in silence; (c) imposes it on scripts and trials.
- **D3. Rule alone or an automatic check too.** (a) Only the rule; (b) the rule and a notice of `tooling/check.py` that does
  not block; (c) the check fails. Lean: (b). A rule that is forgotten leaves no trace, which is what
  happened; (c) would stop tasks for something already merged, and one waiting to be published with others is
  not an error. No network: it uses the last `origin/<branch>` fetched.
- **D4. An ADR.** (a) No: this spec keeps the reasons, the options and the approval, as with 0006 to 0010; (b) ADR 0002.
  Lean: (a). It would repeat this page, and projects do not receive Cato's ADRs.

Decided by the human in HL-39: D1 (b), D2 (a), D3 (b) and D4 (b), an ADR.

## Proposed text

`.claude/flow.md`, after "Close":

> ## 6. Release
>
> A change of the application that merges into the branch that publishes carries a version. `releases` in
> `.claude/check.json` names that branch, the one file with the number, and whether GitHub gets a release.
>
> - Fix: 2.1.0 to 2.1.1. New feature: 2.2.0. Something breaks for its users: 3.0.0. Specs published
>   together are one version, by the largest change. Only documents, tests, specs or a Cato update: none.
> - Before the merge, on the branch: the number and its entry in `CHANGELOG.md`, for the `reviewer` to check.
> - After it: the tag `v<number>` on the published commit, and the GitHub release if set. The request
>   to merge names the version, the tag and the release; the human's yes covers only what it names.
> - `"releases": false`: no versions here. No `releases`: ask the human before that merge and write the answer.

`.claude/check.json` of a project (`not_application` is optional):

```json
"releases": {"branch": "master", "version_file": "src/beteando/__init__.py", "github_release": true,
             "not_application": ["scripts/despliegue"]}
```

The notice, after the result of the check, which it does not change:

> Release notice: 44 commits on origin/master change the application since v2.0 and have no version.

It does not count merges, nor commits that only touch `*.md`, `docs/`, `tests/`, `specs/`, `memory/`, `.claude/`, `tooling/`,
`.github/`, Cato's two metadata files, Git's own files or `not_application`. It says so too if there is no version tag yet, or if
`releases` cannot be used.

Known limits: it does not see that the number differs between two places (one `version_file` and the `reviewer` are for that),
nor whether the size of the jump is right.

## Acceptance checks

`tooling/test_releases.py`, which failed before the change. All but the last run `tooling/check.py` as a user would, in a
synthetic repository, and read what it prints:

1. A change of the application on the publishing branch after the last tag gives the notice, with the count and the tag, and
   the check still passes; with the version tagged, it goes away.
2. Documents, tests, specs, a Cato update and the project's `not_application` do not count.
3. A tag on a branch merged later counts (Radar's way).
4. `false`, or no setting, says nothing.
5. No tag yet, no check command, or a setting that cannot be used: it says so and does not fail.
6. A real update of Cato on a project with `releases` set leaves its `check.json` as it was, and the notice works.
7. `flow.md` states the rule, in 170 words or fewer.

By hand, on scratch clones: Betmaths at `338b9a8` gives 44; Radar with its `not_application` gives none.
