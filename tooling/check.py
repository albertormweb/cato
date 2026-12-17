#!/usr/bin/env python3
"""Run the project check: the one command that must pass before a task closes.

The command lives in `.claude/check.json`:

    {"command": ["python", "-m", "pytest", "-q"],
     "known_failures": ".claude/check-known-failures.txt"}

`known_failures` is optional: a file of pytest node ids, one per line, that
were already failing before Cato was installed. They are deselected so the
check can be green on a project with old red tests, and listed so nobody
forgets them.

Usage:
    python tooling/check.py           # run it, exit with its status
    python tooling/check.py --hook    # as a Claude Code Stop hook

As a Stop hook it blocks the end of the turn (exit 2, reason on stderr) while
the check fails. It skips the run when the working tree is the same as at the
last pass, and stops blocking after `MAX_BLOCKS` consecutive blocks so a
broken environment cannot trap the session; that case is recorded as FAIL in
`.claude/.check-state.json`, which the closing rules still read as not done.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

MAX_BLOCKS = 3
TAIL = 3000


def project_root(start: Path | None = None) -> Path:
    here = (start or Path.cwd()).resolve()
    for p in [here, *here.parents]:
        if (p / ".claude" / "check.json").exists():
            return p
    return here


def load_config(root: Path) -> dict:
    path = root / ".claude" / "check.json"
    if not path.exists():
        return {"command": []}
    return json.loads(path.read_text(encoding="utf-8"))


# Agents' scratch (reviewer copies of old code, auditor probes): never part of the suite.
SCRATCH_DIRS = ("_review", "_audit", ".relay", ".worktrees")


def build_command(root: Path, cfg: dict) -> list[str]:
    cmd = list(cfg.get("command") or [])
    is_pytest = any("pytest" in part for part in cmd)
    if is_pytest:
        cmd += [f"--ignore={d}" for d in SCRATCH_DIRS if (root / d).exists()]
    known = cfg.get("known_failures")
    if cmd and known and is_pytest:
        path = root / known
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                node = line.strip()
                if node and not node.startswith("#"):
                    cmd += ["--deselect", node]
    return cmd


def tree_key(root: Path) -> str | None:
    """A fingerprint of HEAD plus uncommitted changes; None outside git."""
    try:
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True,
                              text=True, check=True).stdout.strip()
        diff = subprocess.run(["git", "diff", "HEAD"], cwd=root, capture_output=True,
                              check=True).stdout
        untracked = subprocess.run(["git", "ls-files", "--others", "--exclude-standard"],
                                   cwd=root, capture_output=True, check=True).stdout
        untracked = b"\n".join(l for l in untracked.splitlines()
                                if l != b".claude/.check-state.json")
    except (OSError, subprocess.CalledProcessError):
        return None
    return hashlib.sha256(head.encode() + diff + untracked).hexdigest()


def state_path(root: Path) -> Path:
    return root / ".claude" / ".check-state.json"


def read_state(root: Path) -> dict:
    try:
        return json.loads(state_path(root).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def write_state(root: Path, state: dict) -> None:
    state_path(root).write_text(json.dumps(state, indent=1), encoding="utf-8")


PYTEST_NO_TESTS = 5  # pytest exit code: no tests were collected


def run_check(root: Path) -> tuple[bool | None, str]:
    """Return (passed, output). passed is None when no command is configured."""
    cmd = build_command(root, load_config(root))
    if not cmd:
        return None, "No check command configured in .claude/check.json."
    try:
        proc = subprocess.run(cmd, cwd=root, capture_output=True, text=True)
    except OSError as exc:
        return False, f"Check command could not start ({cmd[0]}): {exc}"
    out = (proc.stdout + proc.stderr)[-TAIL:]
    if proc.returncode == PYTEST_NO_TESTS and any("pytest" in part for part in cmd):
        # A new project has no tests yet: that is not a failure, but say so.
        return True, out + "\nNote: pytest collected no tests.\n"
    return proc.returncode == 0, out


def hook(root: Path) -> int:
    key = tree_key(root)
    state = read_state(root)
    if key and state.get("last_pass") == key:
        return 0
    passed, out = run_check(root)
    if passed is None:
        return 0
    if passed:
        write_state(root, {"last_pass": key, "blocks": 0, "result": "PASS"})
        return 0
    blocks = int(state.get("blocks", 0)) + 1
    write_state(root, {"last_pass": state.get("last_pass"), "blocks": blocks, "result": "FAIL"})
    if blocks > MAX_BLOCKS:
        print(f"Project check still failing after {MAX_BLOCKS} blocks; letting the turn end. "
              "The task is not done.", file=sys.stderr)
        return 0
    print("Project check failed. Fix it before ending the turn.\n" + out, file=sys.stderr)
    return 2


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    root = project_root()
    if "--hook" in args:
        try:
            sys.stdin.read()
        except OSError:
            pass
        return hook(root)
    passed, out = run_check(root)
    print(out)
    if passed is None:
        return 0
    key = tree_key(root)
    write_state(root, {"last_pass": key if passed else read_state(root).get("last_pass"),
                       "blocks": 0, "result": "PASS" if passed else "FAIL"})
    print("CHECK PASS" if passed else "CHECK FAIL")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
