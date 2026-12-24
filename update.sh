#!/usr/bin/env bash
# Shows what Cato controls in a project, records it in a manifest, or updates it.
# See specs/0002-project-status.md, 0003-adopt-manifest.md and 0007-update-project.md.
#
#   ./update.sh <project-dir> --status   report only, never writes in the project
#   ./update.sh <project-dir> --adopt    creates .cato-manifest.json, nothing else
#   ./update.sh <project-dir> --update   preview of an update, never writes
#   ./update.sh <project-dir> --update --to <commit|version> [--keep <file>] --apply
#                                        writes it, all or nothing, and commits nothing
set -euo pipefail

SELF=${BASH_SOURCE[0]}
while [ -L "$SELF" ]; do  # called through a link: find the real directory
    LINK=$(readlink "$SELF")
    case "$LINK" in /*) SELF=$LINK ;; *) SELF=$(dirname "$SELF")/$LINK ;; esac
done
ROOT=$(cd "$(dirname "$SELF")" && pwd -P)
# Without a Python, py.sh exits 1, which here means "a framework file differs".
sh "$ROOT/tooling/py.sh" -c "" || exit 2
exec sh "$ROOT/tooling/py.sh" -B "$ROOT/tooling/project_status.py" "$@"
