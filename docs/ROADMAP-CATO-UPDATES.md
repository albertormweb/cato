# Roadmap: updating Cato in projects

Goal: update Cato from one shell script in each project, with pinned versions, a
preview, project customisations kept, and recovery after a failure.

This is a plan: a command named here exists only if its phase is done. Reconstructed on
2026-12-23 from the author's phase summary, because the original document was not
available in the session.

| Phase | Delivers | Done when | Status |
|---|---|---|---|
| 0 | Inventory and read-only diagnosis (`specs/0002-project-status.md`) | The report says what Cato controls in a project, and the project is untouched | Done 2026-12-23 |
| 1 | Manifest and explicit adoption, on a sample first | Adopting adds only the manifest; adopting again changes nothing | Done 2026-12-23 (`specs/0003-adopt-manifest.md`) |
| 2 | Update of one project from a pinned revision | Preview by default, explicit apply, tested recovery; compares installed base, local state and target version | Done 2026-12-24 (`specs/0007-update-project.md`) |
| 3 | Betmaths pilot | Works in an isolated copy before the development repository is touched | Merged 2026-12-24; real use pending |
| 4 | Radar Canarias adoption | Its state is checked first; one real feature is built with Cato | Proposed |
| 5 | Míticos FC migration | Migrated from its older Cato, and back to publishing its MVP | Proposed |
| 6 | Local registry, selective or batch updates | Each project has its own independent result | Proposed |
| 7 | Compatibility and stable version | Documented compatibility, one new app from scratch, stable release assessed | Proposed |

## Phase 3 (Betmaths is on 0.7.4 in `develop`)

Betmaths was adopted on 2026-12-23 at Cato 0.7.1 (`c9fe6b5`): the manifest is on its
`develop` branch, merged by the human's decision, and reaches `master` with its next
release.

On 2026-12-24 a fresh clone of `develop` was updated to 0.7.4 (`5d06c2f`), with its real
check in a separate Docker environment:

| Case | Cato 0.7.1 | Cato 0.7.4 |
|---|---|---|
| Normal | 460 passed, 1 skipped, PASS | the same |
| The container does not see the tests | PASS, the turn ends | FAIL, the turn is blocked |
| A new test, not in Git, edited to fail | the turn ends | the turn is blocked |

The update changed `tooling/check.py`, the version and the manifest; the printed undo left
Git clean and the check passing. Not covered: the project's usual bind mounts (the code was
in the image), a session of an agent working with 0.7.4, and Windows. The
same update was merged into its `develop` that day, by the human's decision, and reaches
`master` with its next release. What is left is one real task done there with 0.7.4. Its old
`.claude/commands/post-audit.md` is not touched by an update; removing it is a separate
choice.

## Rules for every phase

- The same version number does not prove the same installation: compare content.
- A project's local state never becomes the official reference by itself.
- Ledger code (`tooling/human_ledger.py`) is Cato's; ledger data
  (`memory/human-ledger.jsonl`) is the project's.
- Not everything under `.claude/` belongs to Cato.
- No private data, personal absolute paths or client content in this repository.
- The severity experiment in `PLANNING.md` goes on unchanged.
