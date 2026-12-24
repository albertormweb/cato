#!/usr/bin/env python3
"""Run the project check: the one command that must pass before a task closes.

The command lives in `.claude/check.json`:

    {"command": ["python", "-m", "pytest", "-q"],
     "known_failures": ".claude/check-known-failures.txt"}

`known_failures` is optional: a file of pytest node ids, one per line, that
were already failing before Cato was installed. They are deselected so the
check can be green on a project with old red tests, and listed so nobody
forgets them.

A pytest command that runs no tests passes only if the project has none, or if every
test it found is a known failure. Otherwise it is a failure: usually the command cannot see
the tests (a container with an empty mount, a wrong directory).

Usage:
    python tooling/check.py           # run it, exit with its status
    python tooling/check.py --hook    # as a Claude Code Stop hook

As a Stop hook it blocks the end of the turn (exit 2, reason on stderr) while
the check fails. It skips the run when the working tree (the content of new files
included, ignored files not) is the same as at the last pass, and stops blocking
after `MAX_BLOCKS` consecutive blocks so a broken environment cannot trap the
session; that case is recorded as FAIL in `.claude/.check-state.json`, which the
closing rules still read as not done.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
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


def file_digest(path: Path) -> bytes:
    """The content of an untracked file; for a link, where it points, as Git does."""
    try:
        if path.is_symlink():
            return hashlib.sha256(os.fsencode(os.readlink(path))).digest()
        if not path.is_file():  # a nested repository, a pipe
            return b""
        digest = hashlib.sha256()
        with path.open("rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                digest.update(chunk)
        return digest.digest()
    except OSError:  # unreadable: only its name counts
        return b""


def tree_key(root: Path) -> str | None:
    """A fingerprint of HEAD, uncommitted changes and untracked files; None outside git."""
    try:
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True,
                              text=True, check=True).stdout.strip()
        diff = subprocess.run(["git", "diff", "HEAD"], cwd=root, capture_output=True,
                              check=True).stdout
        untracked = subprocess.run(["git", "ls-files", "-z", "--others",
                                    "--exclude-standard"],
                                   cwd=root, capture_output=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return None
    key = hashlib.sha256(head.encode() + diff)
    for name in untracked.split(b"\0"):
        if name and name != b".claude/.check-state.json":
            key.update(b"\0" + name + b"\0" + file_digest(root / os.fsdecode(name)))
    return key.hexdigest()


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


def test_files(root: Path) -> list[str]:
    """The project's own test files: pytest's default names, not ignored by Git and not
    agents' scratch. Empty outside Git."""
    try:
        listed = subprocess.run(["git", "ls-files", "-z", "--cached", "--others",
                                 "--exclude-standard"], cwd=root, capture_output=True,
                                check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return []
    paths = {p.decode("utf-8", errors="replace") for p in listed.split(b"\0") if p}
    return sorted(p for p in paths
                  if re.search(r"(^|/)(test_[^/]*|[^/]*_test)\.py$", p)
                  and p.split("/")[0] not in SCRATCH_DIRS and (root / p).is_file())


def collects_tests(root: Path) -> bool:
    """Whether the same command finds tests when the known failures are not left out. By
    exit code: pytest's text changes with -qq, colour and plugins."""
    cmd = build_command(root, {**load_config(root), "known_failures": None})
    try:
        return subprocess.run([*cmd, "--collect-only"], cwd=root,
                              capture_output=True).returncode == 0
    except OSError:
        return False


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
        if "--deselect" in cmd and collects_tests(root):
            return True, out + "\nNote: every test found is a known failure.\n"
        tests = test_files(root)
        if tests:
            return False, out + (
                f"\nNo test ran, but the project has {len(tests)} test file(s), for example "
                f"{tests[0]}. Either the command does not see them (check its directory, or that "
                "the container has the code), or it leaves them all out (-k, -m, skips), or "
                "those files hold no tests.\n")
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
    if hasattr(sys.stdout, "reconfigure"):  # a name the output cannot write must not hide the verdict
        sys.stdout.reconfigure(errors="backslashreplace")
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
