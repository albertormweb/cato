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
the tests (a container with an empty mount, a wrong directory). A `check.json` that cannot
be read is a failure too; no command is not.

`releases` is optional too, for projects that version what they publish (`flow.md`, "Release"):

    "releases": {"branch": "master", "version_file": "app/version.py", "github_release": true,
                 "not_application": ["scripts/deploy"]}

Run by hand, the check then says how many commits on that branch change the application and are
in no version tag. It is a notice: it never changes the result.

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
    """Raises OSError or ValueError if the file is there but cannot be used."""
    path = root / ".claude" / "check.json"
    if not path.exists():
        return {"command": []}
    cfg = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(cfg, dict):
        raise ValueError("it must be a JSON object")
    command = cfg.get("command")
    if command not in (None, "", []) and not (
            isinstance(command, list) and all(isinstance(part, str) for part in command)):
        raise ValueError('"command" must be a list of strings')
    if not isinstance(cfg.get("known_failures") or "", str):
        raise ValueError('"known_failures" must be a path')
    return cfg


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
    # The configuration counts even if Git ignores it.
    key = hashlib.sha256(head.encode() + diff + file_digest(root / ".claude" / "check.json"))
    for name in untracked.split(b"\0"):
        if name and name != b".claude/.check-state.json":
            key.update(b"\0" + name + b"\0" + file_digest(root / os.fsdecode(name)))
    return key.hexdigest()


def state_path(root: Path) -> Path:
    return root / ".claude" / ".check-state.json"


def read_state(root: Path) -> dict:
    try:
        state = json.loads(state_path(root).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(state, dict) or not isinstance(state.get("blocks", 0), int):
        return {}
    return state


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
    try:
        cmd = build_command(root, load_config(root))
    except (OSError, ValueError) as exc:
        return False, ("The check cannot run: .claude/check.json, or the known-failures file it "
                       f"names, cannot be used ({exc}).\n")
    if not cmd:
        return None, "No check command configured in .claude/check.json."
    try:
        # Undecodable bytes are replaced: a crash here would exit 1, which does not block.
        proc = subprocess.run(cmd, cwd=root, capture_output=True, text=True, errors="replace")
    except (OSError, ValueError) as exc:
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


# Never the application: documents, tests, and the files of the flow and of Git.
NOT_APPLICATION = ("*.md", "docs", "specs", "memory", ".claude", "tooling", ".github",
                   ".framework-version", ".cato-manifest.json", ".gitignore", ".gitattributes")
TESTS = ("tests/**", "test/**", "__tests__/**", "test_*.py", "*_test.py", "*.test.*", "*.spec.*")


def release_notice(root: Path) -> str | None:
    """What the branch that publishes has and no version tag does, whatever branch the tag is on.
    No network: it reads the last `origin/<branch>` fetched, or the local one if there is none."""
    def git(*args: str) -> str | None:
        try:
            done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True,
                                  errors="replace")
        except (OSError, ValueError):
            return None
        return done.stdout.strip() if done.returncode == 0 else None

    unusable = "Release notice: `releases` in .claude/check.json cannot be used: "
    try:
        cfg = load_config(root).get("releases")
    except (OSError, ValueError):
        return None  # the check already failed for this
    if cfg is None or cfg is False:
        return None
    branch = cfg.get("branch") if isinstance(cfg, dict) else None
    if not isinstance(branch, str) or not branch:
        return unusable + 'it needs a "branch", or must be false.'
    version_file = cfg.get("version_file")
    if not isinstance(version_file, str) or not (root / version_file).is_file():
        return unusable + 'its "version_file" must be the file that holds the number.'
    extra = cfg.get("not_application") or []
    if not isinstance(extra, list) or not all(isinstance(p, str) and p for p in extra):
        return unusable + '"not_application" must be a list of paths.'
    ref = next((r for r in (f"refs/remotes/origin/{branch}", f"refs/heads/{branch}")
                if git("rev-parse", "--verify", "--quiet", r)), None)
    if ref is None:
        return unusable + f"there is no branch {branch}."
    # v1.1 above v1.1-rc1
    tags = (git("-c", "versionsort.suffix=-", "tag", "--merged", ref, "--list", "v[0-9]*",
                "--sort=-v:refname") or "").split()
    found = git("rev-list", "--count", "--no-merges", ref, "--not", "--glob=refs/tags/v[0-9]*",
                "--", ".", *(f":(exclude){p}" for p in (*NOT_APPLICATION, *extra)),
                *(f":(exclude,glob)**/{p}" for p in TESTS))
    if found is None:
        return unusable + "Git does not accept its paths."
    if found == "0":
        return None
    one = found == "1"
    return (f"Release notice: {found} commit{'' if one else 's'} on "
            f"{ref.split('/', 2)[2]} change{'s' if one else ''} the application "
            + (f"since {tags[0]} " if tags else "") + f"and {'has' if one else 'have'} no version.")


def pass_key(root: Path, before: str | None) -> str | None:
    """What to record after a pass: nothing if the tree changed during the run, because it is
    not known which version the check saw."""
    return before if tree_key(root) == before else None


def hook(root: Path) -> int:
    key = tree_key(root)
    state = read_state(root)
    if key and state.get("last_pass") == key:
        if state.get("blocks"):  # back to a tree that passed: the next failure is a new one
            write_state(root, {"last_pass": key, "blocks": 0, "result": "PASS"})
        return 0
    passed, out = run_check(root)
    if passed is None:
        return 0
    if passed:
        write_state(root, {"last_pass": pass_key(root, key), "blocks": 0, "result": "PASS"})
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
            # Bytes: its content is not used, and decoding it could fail.
            getattr(sys.stdin, "buffer", sys.stdin).read()
        except (OSError, AttributeError):
            pass
        return hook(root)
    key = tree_key(root)
    passed, out = run_check(root)
    if hasattr(sys.stdout, "reconfigure"):  # a name the output cannot write must not hide the verdict
        sys.stdout.reconfigure(errors="backslashreplace")
    print(out)
    notice = release_notice(root)
    if passed is None:
        if notice:
            print(notice)
        return 0
    state = read_state(root)
    last_pass = state.get("last_pass")
    if passed:
        last_pass = pass_key(root, key)
    elif last_pass == key:  # the same tree fails now: its old pass no longer counts
        last_pass = None
    # A failure by hand keeps the count of blocks, or the limit would never be reached.
    write_state(root, {"last_pass": last_pass,
                       "blocks": 0 if passed else state.get("blocks", 0),
                       "result": "PASS" if passed else "FAIL"})
    print("CHECK PASS" if passed else "CHECK FAIL")
    if notice:
        print(notice)
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
