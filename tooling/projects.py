#!/usr/bin/env python3
"""The projects on this computer that use Cato-lite: who is behind, and updating several at once (spec 0020).

    python3 tooling/projects.py add ../my-project ../other     # remember them
    python3 tooling/projects.py remove my-project              # forget it; the project is not touched
    python3 tooling/projects.py status [name ...]              # one line each, writes nothing
    python3 tooling/projects.py update [name ...]              # preview of the last release, writes nothing
    python3 tooling/projects.py update <name ...|--all> --to <version|commit> --apply

The list is ~/.cato/projects.txt, one path per line. Each project is examined and updated by `update.sh`, on its own:
what happens in one does not stop the others. Nothing is committed, and a project with uncommitted changes is skipped.
"""

from __future__ import annotations

import argparse
import shlex
import signal
import subprocess
import sys
from pathlib import Path

import manifest
import project_status as ps
import project_update as pu
from check import git_out

# As update.sh says them.
UNDO = "To undo it before that, in the project:"
BY_HAND = "Cato changed its CLAUDE.md."
DONE = ("up to date", "behind", "ahead", "would update", "updated")  # any other state is a problem


def read_list(path: Path) -> list[Path]:
    if not path.exists():
        return []
    try:
        lines = [line.strip() for line in path.read_text(encoding="utf-8-sig").splitlines()]
    except (OSError, UnicodeDecodeError) as exc:
        raise SystemExit(f"{path} cannot be read: {exc}") from exc
    return list(dict.fromkeys(entry(line) for line in lines if line and not line.startswith("#")))


def entry(line: str) -> Path:
    return Path(line.strip()).expanduser()


def chosen(projects: list[Path], names: list[str]) -> list[Path]:
    """The projects with those names or paths. Two folders with the same name need the path."""
    picked = []
    for name in names:
        found = [p for p in projects if p.name == name] or [p for p in projects if p == Path(name).resolve()]
        if len(found) != 1:
            raise SystemExit(f"{name}: " + ("several projects have that name, give the path" if found
                                            else "not in the list, see `add`"))
        picked += found
    return list(dict.fromkeys(picked))


def last_release() -> str | None:
    """The newest version with a tag in this Cato's history."""
    tags = [t[1:] for t in ps.git("tag", "--merged", "HEAD", "--list", "v*").decode().split()]
    found = [t for t in tags if pu.VERSION.fullmatch(t)]
    return max(found, key=lambda t: [int(n) for n in t.split(".")], default=None)


def released(target: str) -> str:
    """The commit of a released version: later commits can declare the same number before the next release."""
    if not pu.VERSION.fullmatch(target):
        return target
    commit = git_out(ps.ROOT, "rev-parse", "--verify", "--quiet", f"refs/tags/v{target}^{{commit}}")
    return commit.strip() if commit else target


def run_update(project: Path, *args: str) -> subprocess.CompletedProcess:
    # The same program that update.sh starts, without depending on a shell.
    return subprocess.run([sys.executable, "-B", str(Path(ps.__file__)), str(project), *args],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")


def look(project: Path, target: str) -> tuple[str, str, str]:
    """(version, state, note) of a project against a target, without writing."""
    if not project.is_dir():
        return "?", "not found", "the folder does not exist"
    try:
        version = (project / ps.VERSION_FILE).read_text(encoding="utf-8").strip()
    except (OSError, UnicodeDecodeError):
        return "?", "stopped", "Cato is not installed there"
    if not (project / manifest.NAME).exists():
        return version, "not adopted", f"first ./update.sh {shlex.quote(str(project))} --adopt, and commit it"
    try:
        base = pu.find_base(project)
        wanted = released(target)
        if wanted != target:  # a commit: it can be compared before asking whether it comes after
            if ps.shipped(wanted) == ps.shipped(base):
                return version, "up to date", ""
            if git_out(ps.ROOT, "merge-base", "--is-ancestor", wanted, base) is not None:
                return version, "ahead", f"it has a later commit, {base[:12]}"
        commit = pu.find_target(wanted, base)
    except pu.Refused as exc:
        return version, "stopped", str(exc)
    return version, "up to date" if ps.shipped(commit) == ps.shipped(base) else "behind", ""


def changes(project: Path) -> int | None:
    """How many files have uncommitted changes; None without Git. Without the locks, Git writes nothing."""
    # Nor does it start the program that the project may have set as its file watcher.
    out = git_out(project, "-c", "core.fsmonitor=false", "--no-optional-locks", "status", "--porcelain",
                  "--untracked-files=normal", "-z", "--", ".")
    return None if out is None else sum(1 for entry in out.split("\0") if entry)


def paragraph(text: str, start: str) -> str:
    """The paragraph of update.sh that starts like that, or nothing."""
    return next((p.strip() for p in text.split("\n\n") if p.strip().startswith(start)), "")


def update(project: Path, target: str, write: bool) -> tuple[str, str, str, str]:
    """(version, state, note, what the human needs of what update.sh said)."""
    version, state, note = look(project, target)
    if state != "behind":
        return version, state, note, ""
    pending = changes(project)
    if pending is None:
        return version, "skipped", "it has no Git to undo the update with", ""
    if pending:
        return version, "skipped", (f"{pending} uncommitted changes: commit them first, or if they are "
                                    "an update cut short, finish it with update.sh"), ""
    out = run_update(project, "--update", "--to", released(target), *(["--apply"] if write else []))
    if out.returncode:
        return version, "stopped", "see below", f"{out.stdout}\n{out.stderr}".strip()
    by_hand = paragraph(out.stdout, BY_HAND)
    if by_hand:
        by_hand += "\n"
    if write:
        undo = out.stdout.partition(UNDO)[2].rstrip()
        return (version, "updated", f"to {target}, not committed",
                f"{by_hand}To undo it before committing, in the project:{undo}")
    return version, "would update", f"to {target}", by_hand.rstrip()


def cell(text: str) -> str:
    return ps.printable(text).replace("|", "\\|")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0], allow_abbrev=False)
    parser.add_argument("--registry", type=Path, default=Path.home() / ".cato" / "projects.txt",
                        help="the list of projects")
    actions = parser.add_subparsers(dest="action", required=True)
    for name in ("add", "remove", "status", "update"):
        sub = actions.add_parser(name, allow_abbrev=False)
        sub.add_argument("projects", nargs="+" if name in ("add", "remove") else "*")
        if name == "update":
            sub.add_argument("--to", metavar="COMMIT|VERSION", help="the target (default: the last release)")
            sub.add_argument("--all", action="store_true", help="every project of the list")
            sub.add_argument("--apply", action="store_true", help="write it; needs --to, and names or --all")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")
    known = read_list(args.registry)

    if args.action == "add":
        new = [Path(p).resolve() for p in args.projects]
        for path in new:
            if not (path / ps.VERSION_FILE).is_file() or (path / "tooling" / "project_status.py").exists():
                parser.error(f"{path}: not a project with Cato installed")
        fresh = [p for p in dict.fromkeys(new) if p not in known]
        args.registry.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        old = args.registry.read_text(encoding="utf-8-sig") if args.registry.exists() else ""
        args.registry.write_text(old + ("\n" if old and not old.endswith("\n") else "")
                                 + "".join(f"{p}\n" for p in fresh), encoding="utf-8")
        print(f"{len(fresh)} added, {len(known) + len(fresh)} in {args.registry}")
        return 0
    if args.action == "remove":
        gone = chosen(known, args.projects)
        kept = [line for line in args.registry.read_text(encoding="utf-8-sig").splitlines()
                if entry(line) not in gone]
        args.registry.write_text("".join(f"{line}\n" for line in kept), encoding="utf-8")
        print(f"{len(gone)} removed from the list; the projects were not touched")
        return 0

    write = args.action == "update" and args.apply
    if args.action == "update" and args.to == "":
        parser.error("--to is empty")
    if write and args.to is None:
        parser.error("--apply needs --to: the version or commit that the preview shows")
    if write and not args.projects and not args.all:
        parser.error("--apply needs the names of the projects, or --all")
    if args.action == "update" and args.all and args.projects:
        parser.error("names or --all, not both")
    projects = chosen(known, args.projects) if args.projects else known
    if not projects:
        parser.error(f"no projects in {args.registry}: use `add` first")
    target = (args.to if args.action == "update" else None) or last_release()
    if target is None:
        parser.error("this Cato has no released version (a tag such as v0.9.0): use --to")

    print(f"Target: {cell(target)}\n\n| Project | Cato | State | Branch | Note |\n|---|---|---|---|---|")
    details, states = [], []
    names = [p.name for p in projects]
    stop: list[int] = []
    # Ctrl-C reaches update.sh too, which leaves its project whole. Here it only means not to start another one.
    signal.signal(signal.SIGINT, lambda number, frame: stop.append(number))
    for project in projects:
        if stop:
            break
        name = project.name if names.count(project.name) == 1 else str(project)
        said = ""
        try:
            if args.action == "status":
                version, state, note = look(project, target)
            else:
                version, state, note, said = update(project, target, write)
        except Exception as exc:  # noqa: BLE001 - one project must not stop the others
            version, state, note = "?", "stopped", f"{type(exc).__name__}: {exc}"
        branch = (git_out(project, "branch", "--show-current") or "").strip() if project.is_dir() else ""
        states.append(state)
        if said:
            details.append((name, said))
        print("| " + " | ".join(map(cell, (name, version, state, branch or "-", note))) + " |", flush=True)
    if "updated" in states:
        print("\nIn each updated project: run its check, review the changes and commit them.")
    for name, said in details:
        print(f"\n{cell(name)}:\n{said}")
    if "would update" in states:
        print("\nTo apply it, with the names you choose or --all:\n  python3 tooling/projects.py update <name ...> "
              f"--to {cell(target)} --apply")
    if stop:
        print(f"\nInterrupted: {len(projects) - len(states)} of {len(projects)} projects were not looked at.")
    return 0 if not stop and all(s in DONE for s in states) else 1


if __name__ == "__main__":
    sys.exit(main())
