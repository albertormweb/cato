#!/usr/bin/env bash
# Installs the Cato-lite flow into a project directory: a new, empty one or an
# existing codebase. Copies only the framework files from this repository, never
# Cato's own specs, memory or benchmarks. See docs/FIRST-PROJECT.md and docs/ADOPT.md.
#
#   ./setup.sh <target-dir>                      asks for name, stack and test command
#   ./setup.sh <target-dir> --name N --stack S --check "pytest -q"   no questions
#                                              (--check "" when there are no tests yet)
#
# Refuses a target that already has its own Claude setup (.claude/settings.json, agents,
# skills, commands), tooling/check.py or tooling/safety.py. A .claude/settings.local.json alone is kept.
set -euo pipefail

SRC=$(cd "$(dirname "$0")" && pwd)
TARGET=""
NAME=""
STACK=""
CHECK=""
CHECK_SET=0

while [ $# -gt 0 ]; do
    case "$1" in
        --name) NAME=$2; shift 2 ;;
        --stack) STACK=$2; shift 2 ;;
        --check) CHECK=$2; CHECK_SET=1; shift 2 ;;
        -h|--help) sed -n '2,10p' "$0"; exit 0 ;;
        *) [ -z "$TARGET" ] || { echo "one target only" >&2; exit 2; }; TARGET=$1; shift ;;
    esac
done
[ -n "$TARGET" ] || { echo "usage: ./setup.sh <target-dir> [--name N] [--stack S] [--check CMD]" >&2; exit 2; }

mkdir -p "$TARGET"
TARGET=$(cd "$TARGET" && pwd)
[ "$TARGET" != "$SRC" ] || { echo "the target must be another directory, not the Cato repository" >&2; exit 2; }
# A .claude/ with only local settings (settings.local.json) is fine; anything else is
# someone's existing setup, which this script must not overwrite.
for p in .claude/settings.json .claude/agents .claude/skills .claude/commands .claude/flow.md tooling/check.py tooling/safety.py; do
    if [ -e "$TARGET/$p" ]; then
        echo "$TARGET already has $p." >&2
        echo "Move or rename what the project has there first (see docs/ADOPT.md)." >&2
        exit 1
    fi
done

[ -n "$NAME" ] || read -rp "Project name: " NAME
[ -n "$STACK" ] || read -rp "Stack (e.g. Python 3.12, FastAPI, PostgreSQL): " STACK
[ "$CHECK_SET" = 1 ] || read -rp "Command that runs the tests (e.g. python3 -m pytest -q; Enter for none yet): " CHECK

# Windows often has only `python`, or a `python3` that is not Python.
py() { sh "$SRC/tooling/py.sh" "$@"; }
py -c "" || exit 2

# --- framework files --------------------------------------------------------
mkdir -p "$TARGET/tooling" "$TARGET/specs" "$TARGET/memory/adr"
# Local state is never copied.
py - "$SRC/.claude" "$TARGET/.claude" <<'PY'
import shutil, sys
shutil.copytree(sys.argv[1], sys.argv[2], dirs_exist_ok=True,
                ignore=shutil.ignore_patterns("settings.local.json", ".check-state.json"))
PY
cp "$SRC/tooling/check.py" "$SRC/tooling/human_ledger.py" "$SRC/tooling/py.sh" "$SRC/tooling/safety.py" "$TARGET/tooling/"
cp "$SRC/specs/TEMPLATE.md" "$TARGET/specs/TEMPLATE.md"
cp "$SRC/memory/adr/0000-template.md" "$TARGET/memory/adr/0000-template.md"

# --- CLAUDE.md: the entrypoint, plus whatever the project already had ---------
OLD_CLAUDE=""
[ ! -f "$TARGET/CLAUDE.md" ] || OLD_CLAUDE=$(cat "$TARGET/CLAUDE.md")
py - "$SRC/CLAUDE.md" "$TARGET/CLAUDE.md" "$NAME" "$STACK" "$OLD_CLAUDE" <<'PY'
import sys
src, dst, name, stack, old = sys.argv[1:6]
text = open(src, encoding="utf-8").read().replace("<PROJECT_NAME>", name).replace("<STACK>", stack)
if old.strip():
    body = old.replace("# CLAUDE.md\n", "", 1).strip()
    text = text.rstrip() + "\n\n## Project details\n\n" + body + "\n"
open(dst, "w", encoding="utf-8", newline="\n").write(text)
PY

# --- project check: the command the Stop hook runs ---------------------------
py - "$TARGET/.claude/check.json" "$CHECK" <<'PY'
import json, shlex, sys
path, check = sys.argv[1:3]
cfg = {"command": shlex.split(check), "known_failures": None}
open(path, "w", encoding="utf-8", newline="\n").write(json.dumps(cfg, indent=2) + "\n")
PY

# --- state files (never overwritten) ----------------------------------------
new_file() { [ -e "$1" ] || printf '%s' "$2" > "$1"; }
new_file "$TARGET/memory/decisions.md" $'# Decision ledger\n\nChoices taken without a human decision (`ASSUMED-n`).\n'
new_file "$TARGET/memory/agent-log.md" $'# Agent log\n\nSubagent reports, verbatim.\n'
new_file "$TARGET/memory/human-ledger.jsonl" ""
new_file "$TARGET/PLANNING.md" $'# PLANNING\n\n## Now\n\n## Pending approval\n\n## Blocked\n'
new_file "$TARGET/TECH-DEBT.md" $'# TECH-DEBT\n'
cp "$SRC/.framework-version" "$TARGET/.framework-version"

# --- git attributes and ignores (appended, existing lines kept) ---------------
add_lines() {
    local file=$1; shift
    touch "$file"
    # Without a final newline, the first line added would join the last one, and `.env` would stop being ignored.
    [ -z "$(tail -c 1 "$file")" ] || printf '\n' >> "$file"
    for line in "$@"; do grep -qxF -- "$line" "$file" || printf '%s\n' "$line" >> "$file"; done
}
add_lines "$TARGET/.gitattributes" "*.sh text eol=lf" "*.jsonl text eol=lf"
add_lines "$TARGET/.gitignore" "**/.claude/settings.local.json" ".claude/.check-state.json" \
    "_review/" "_audit/" ".relay/" ".worktrees/"
case "$CHECK" in
    # Python projects: without these, the first agent commit carries bytecode (seen in testing)
    *python*|*pytest*) add_lines "$TARGET/.gitignore" "__pycache__/" ".pytest_cache/" ;;
esac
if grep -qxE '/?\.claude/?' "$TARGET/.gitignore"; then
    # The flow lives in .claude/ and must be versioned; local state stays ignored above.
    grep -vxE '/?\.claude/?' "$TARGET/.gitignore" > "$TARGET/.gitignore.tmp" && mv "$TARGET/.gitignore.tmp" "$TARGET/.gitignore"
    echo "note: removed the line that ignored all of .claude/ from .gitignore"
fi

# --- verify -----------------------------------------------------------------
cd "$TARGET"
[ -d .git ] || git init -q
py tooling/human_ledger.py verify > /dev/null

PYTHON=python3
python3 -c "" 2>/dev/null || PYTHON=python

cat <<EOF

Cato-lite installed in $TARGET.

Next:
  1. Commit it on a branch:   git checkout -b cato-lite && git add -A && git commit -m "Adopt cato-lite"
     Before that: memory/human-ledger.jsonl will hold your messages to the agent. To keep it out of Git,
     read "What it records of what you write" in Cato's docs/FIRST-PROJECT.md.
EOF
if [ -n "$CHECK" ]; then
    cat <<EOF
  2. Run the check once:      $PYTHON tooling/check.py
     Tests that already fail: list their ids in .claude/check-known-failures.txt,
     set "known_failures" to that path in .claude/check.json, note them in TECH-DEBT.md.
EOF
else
    echo "  2. No test command yet: set \"command\" in .claude/check.json as soon as there are tests."
fi
cat <<EOF
  3. Open Claude Code in $TARGET and describe the first task. See docs/FIRST-PROJECT.md.
EOF
