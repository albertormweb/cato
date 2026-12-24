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
| 2 | Update of one project from a pinned revision | Preview by default, explicit apply, tested recovery; compares installed base, local state and target version | Spec pending approval (`specs/0007-update-project.md`) |
| 3 | Betmaths pilot | Works in an isolated copy before the development repository is touched | Proposed |
| 4 | Radar Canarias adoption | Its state is checked first; one real feature is built with Cato | Proposed |
| 5 | Míticos FC migration | Migrated from its older Cato, and back to publishing its MVP | Proposed |
| 6 | Local registry, selective or batch updates | Each project has its own independent result | Proposed |
| 7 | Compatibility and stable version | Documented compatibility, one new app from scratch, stable release assessed | Proposed |

## Next: phase 2 (spec written, not built)

Betmaths was adopted on 2026-12-23 at Cato 0.7.1 (`c9fe6b5`): the manifest is on its
`develop` branch, merged by the human's decision, and reaches `master` with its next
release. `specs/0007-update-project.md` holds what was left to decide: conflicts, which
part of `CLAUDE.md` an update may touch, and recovery. It proposes that an update never
touches Betmaths's old `.claude/commands/post-audit.md`; removing it is a separate choice.

## Rules for every phase

- The same version number does not prove the same installation: compare content.
- A project's local state never becomes the official reference by itself.
- Ledger code (`tooling/human_ledger.py`) is Cato's; ledger data
  (`memory/human-ledger.jsonl`) is the project's.
- Not everything under `.claude/` belongs to Cato.
- No private data, personal absolute paths or client content in this repository.
- The severity experiment in `PLANNING.md` goes on unchanged.
