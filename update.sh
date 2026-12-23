#!/usr/bin/env bash
# Shows what Cato controls in a project and how it differs from what Cato shipped.
# Read-only: it never writes in the project. See specs/0002-project-status.md.
#
#   ./update.sh <project-dir> --status
set -euo pipefail

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
# Without a Python, py.sh exits 1, which here means "a framework file differs".
sh "$ROOT/tooling/py.sh" -c "" || exit 2
exec sh "$ROOT/tooling/py.sh" -B "$ROOT/tooling/project_status.py" "$@"
