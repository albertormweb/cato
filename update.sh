#!/usr/bin/env bash
# Shows what Cato controls in a project, or records it in a manifest.
# See specs/0002-project-status.md and specs/0003-adopt-manifest.md.
#
#   ./update.sh <project-dir> --status   report only, never writes in the project
#   ./update.sh <project-dir> --adopt    creates .cato-manifest.json, nothing else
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
