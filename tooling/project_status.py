#!/usr/bin/env python3
"""Status, adoption and update of Cato in a project (`./update.sh <project> ...`).

Compares the project with the commit of this repository that declares the same version
and fits it best, or with the one its manifest names if Cato's history confirms it. Never
with the working copy: that may hold uncommitted edits. Nothing in the project is
executed, links are not followed, and only paths that Cato ships, or shipped once, are
opened. `--adopt` creates the manifest (manifest.py) when the status is
0, and writes nothing else; `--status` writes nothing at all. `--update` is in
project_update.py.

Exit codes: 0 nothing to decide; 1 a framework file is modified, missing or a link, a
shared file is missing, a link or without what Cato needs in it, or the manifest does not
describe the project; 2 wrong use or not a Cato project; 3 origin not verified; 4
something could not be read or written. The most serious wins: 4, 3, 1.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import stat
import subprocess
import sys
from collections import Counter
from pathlib import Path

import manifest

ROOT = Path(__file__).resolve().parents[1]
VERSION_FILE = ".framework-version"
FIRST_VERSION = (0, 7)  # the first one that setup.sh installs with this inventory

# What setup.sh installs besides .claude/, by owner. test_project_status.py fails if
# setup.sh installs a path that is not classified here.
SHARED = ("CLAUDE.md", ".claude/config.md", ".gitattributes", ".gitignore")
PROJECT = (".claude/check.json", "PLANNING.md", "TECH-DEBT.md", "memory/decisions.md",
           "memory/agent-log.md", "memory/human-ledger.jsonl")
GIT_LINES = {  # what setup.sh adds for every project
    ".gitattributes": ("*.sh text eol=lf", "*.jsonl text eol=lf"),
    ".gitignore": ("**/.claude/settings.local.json", ".claude/.check-state.json",
                   "_review/", "_audit/", ".relay/", ".worktrees/"),
}
TEMPLATE = "memory/adr/0000-template.md"
FRAMEWORK = (".claude/agents/auditor.md", ".claude/agents/reviewer.md", ".claude/flow.md",
             ".claude/minimalism-ladder.md", ".claude/rules-hard.md", ".claude/settings.json",
             ".claude/skills/.gitkeep", ".claude/skills/README.md", "specs/TEMPLATE.md",
             "tooling/check.py", "tooling/human_ledger.py", "tooling/py.sh",
             "tooling/safety.py")
LEFT_OUT = (".claude/commands/post-audit.md",)  # in 0.7's .claude/, skipped by its setup.sh

LISTED = (".claude", ".claude/agents", ".claude/commands", ".claude/skills", "tooling")
LOCAL = (".claude/settings.local.json", ".claude/.check-state.json")
NOISE = ("__pycache__", ".DS_Store")

NOTHING, DECIDE, USAGE, UNVERIFIED, READ_ERROR = 0, 1, 2, 3, 4
MEANING = {
    NOTHING: "nothing to decide",
    DECIDE: "something needs a decision",
    UNVERIFIED: "the origin is not verified",
    READ_ERROR: "something could not be read, the report is incomplete",
}


# --- Cato's committed history -------------------------------------------------


def git(*args: str, stdin: str | None = None) -> bytes:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.run(["git", "-C", str(ROOT), "--literal-pathspecs", *args], env=env, check=True,
                          input=None if stdin is None else stdin.encode(),
                          capture_output=True).stdout


def lf(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n")


def owner(path: str) -> str:
    if path in SHARED:
        return "shared"
    if path in PROJECT:
        return "project"
    return "template" if path == TEMPLATE else "framework"


def shipped(commit: str) -> dict[str, str]:
    """path -> blob id, for what setup.sh would copy from that commit."""
    out = git("ls-tree", "-r", "-z", commit, "--", ".claude", "CLAUDE.md", TEMPLATE, *FRAMEWORK)
    files = {}
    for entry in out.decode("utf-8").split("\0"):
        if entry:
            meta, path = entry.split("\t", 1)
            if path not in LOCAL + PROJECT + LEFT_OUT:
                files[path] = meta.split()[2]
    return files


def commits_declaring(version: str) -> list[str]:
    """Commits whose version file says `version`, oldest first."""
    if git("rev-parse", "--show-prefix").strip():
        return []  # this copy of Cato is not a repository of its own
    commits = git("rev-list", "--reverse", "--topo-order", "HEAD").decode().split()
    query = "".join(f"{c}:{VERSION_FILE}\n" for c in commits)
    found = git("cat-file", "--batch-check=%(objectname) %(objecttype)", stdin=query)
    blobs = [line.split()[0] if line.endswith(" blob") else None
             for line in found.decode().splitlines()]
    same = {b for b in set(blobs) if b and git("cat-file", "blob", b).decode().strip() == version}
    return [c for c, b in zip(commits, blobs) if b in same]


def once_shipped(path: str, data: bytes) -> str | None:
    """The latest commit in which Cato had this exact content at this path."""
    for commit in git("log", "--format=%H", "HEAD", "--", path).decode().split():
        try:
            if lf(git("cat-file", "blob", f"{commit}:{path}")) == lf(data):
                return commit
        except subprocess.CalledProcessError:
            continue  # the commit that removed it
    return None


# --- the project --------------------------------------------------------------


class Unread(Exception):
    """A path that exists but was not read; `error` if it should have been readable."""

    def __init__(self, note: str, error: bool = False):
        super().__init__(note)
        self.note, self.error = note, error


def kind(project: Path, path: str) -> str | None:
    """'file', 'dir' or None if absent. Raises Unread for links and special files."""
    current, mode = project, stat.S_IFDIR
    for part in path.split("/"):
        current = current / part
        try:
            info = os.lstat(current)
        except (FileNotFoundError, NotADirectoryError):
            return None
        except OSError as exc:
            raise Unread(f"could not read: {exc.strerror}", error=True) from exc
        folder = current.parent.relative_to(project).as_posix()
        if folder in LISTED and not exact_name(current):
            return None
        mode = info.st_mode
        # 0x400: a Windows reparse point, which includes junctions.
        if stat.S_ISLNK(mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise Unread("link, not followed")
    if stat.S_ISDIR(mode):
        return "dir"
    if stat.S_ISREG(mode):
        return "file"
    raise Unread("not a regular file")


def exact_name(path: Path) -> bool:
    """False if the disk ignores case and the entry is really called something else."""
    try:
        return path.name in os.listdir(path.parent)
    except OSError:
        return True  # cannot tell


def read(project: Path, path: str) -> bytes | None:
    found = kind(project, path)
    if found is None:
        return None
    if found == "dir":
        raise Unread("a directory where Cato has a file")
    try:
        return (project / path).read_bytes()
    except OSError as exc:
        raise Unread(f"could not read: {exc.strerror}", error=True) from exc


class Report:
    def __init__(self) -> None:
        self.rows: dict[str, tuple[str, str, str]] = {}
        self.codes = {NOTHING}
        self.to_decide: list[str] = []
        self.manifest: dict | None = None  # what --adopt would write

    def add(self, path: str, status: str, who: str, note: str = "", decide: bool = False) -> None:
        self.rows[path] = (status, who, note)
        if decide or (who in ("framework", "shared")
                      and status in ("customised", "absent", "uncertain")):
            self.codes.add(DECIDE)
            self.to_decide.append(path)

    def unread(self, path: str, who: str, exc: Unread) -> None:
        self.add(path, "uncertain", who, exc.note)
        if exc.error:
            self.codes.add(READ_ERROR)

    @property
    def code(self) -> int:
        return max(self.codes)


def declared_version(project: Path, report: Report) -> str | None:
    try:
        data = read(project, VERSION_FILE)
    except Unread as exc:
        report.unread(VERSION_FILE, "metadata", exc)
        return None
    if data is None:
        report.add(VERSION_FILE, "absent", "metadata")
        return None
    text = data.decode("utf-8", errors="replace").strip()
    if re.fullmatch(r"[0-9]{1,6}(\.[0-9]{1,6}){1,3}", text):
        return text
    report.add(VERSION_FILE, "uncertain", "metadata", "does not hold a version number")
    return None


def framework_hashes(files: dict[str, str]) -> dict[str, str]:
    return {path: hashlib.sha256(lf(git("cat-file", "blob", blob))).hexdigest()
            for path, blob in files.items() if owner(path) == "framework"}


def expected_manifest(version: str, commit: str, files: dict[str, str], missing=()) -> dict:
    template = {p: "absent" if p in missing else "present"
                for p in files if owner(p) == "template"}
    return manifest.build(version, commit, framework_hashes(files), list(SHARED), template)


def adopted_reference(project: Path, version: str, commits: list[str]) -> str | None:
    """The commit the manifest names, if Cato's own history confirms what it says."""
    try:
        data = read(project, manifest.NAME)
    except Unread:
        return None
    found = manifest.parse(data) if data is not None else None
    commit = found.get("reference") if found else None
    if commit not in commits:
        return None
    expected = expected_manifest(version, commit, shipped(commit))
    return commit if manifest.same_installation(found, expected) else None


def find_reference(project: Path, version: str | None):
    """(commit, files, how it was found), or (None, {}, why there is none)."""
    if version is None:
        return None, {}, "the project declares no usable version"
    if tuple(int(n) for n in version.split(".")) < FIRST_VERSION:
        return None, {}, "older than 0.7, whose installed files are not in this inventory"
    try:
        commits = commits_declaring(version)
    except (OSError, subprocess.CalledProcessError):
        return None, {}, "Cato's Git history is not available"
    if not commits:
        return None, {}, "no commit in this Cato repository declares that version"
    adopted = adopted_reference(project, version, commits)
    if adopted:
        return adopted, shipped(adopted), "the commit in the project's manifest"

    local: dict[str, bytes | None] = {}
    fits: dict[tuple, list] = {}  # distinct content -> [score, first commit, files]
    for commit in commits:
        files = shipped(commit)
        key = tuple(sorted(files.items()))
        if key in fits:
            continue
        equal = 0
        for path, blob in files.items():
            if path == "CLAUDE.md":
                continue  # rendered for each project, never equal
            if path not in local:
                try:
                    data = read(project, path)
                except Unread:
                    data = None
                local[path] = None if data is None else lf(data)
            same = local[path] is not None and local[path] == lf(git("cat-file", "blob", blob))
            equal += 1 if same else -1
        fits[key] = [equal, commit, files]
    best = max(score for score, _, _ in fits.values())
    top = [(commit, files) for score, commit, files in fits.values() if score == best]
    framework = {tuple(sorted((p, b) for p, b in files.items() if owner(p) == "framework"))
                 for _, files in top}
    if len(framework) > 1:
        return None, {}, f"{len(top)} different contents of that version fit equally well"
    commit, files = top[0]
    return commit, files, (f"first commit with this content; commits declaring {version}: "
                           f"{len(commits)}, distinct contents: {len(fits)}")


def compare(project: Path, path: str, reference: bytes, report: Report) -> None:
    who = owner(path)
    try:
        data = read(project, path)
    except Unread as exc:
        report.unread(path, who, exc)
        return
    if data is None:
        report.add(path, "absent", who, "optional" if who == "template" else "")
        return
    same, same_text = data == reference, lf(data) == lf(reference)
    if path == "CLAUDE.md":
        lines = {line.strip() for line in data.decode("utf-8", errors="replace").splitlines()}
        imports = [l.strip() for l in reference.decode("utf-8").splitlines() if l.startswith("@")]
        missing = [i for i in imports if i not in lines]
        note = f"missing imports: {', '.join(missing)}" if missing else "imports Cato's rules"
        report.add(path, "shared", who, note, decide=bool(missing))
    elif who == "shared":
        report.add(path, "shared", who, "same as the reference" if same_text
                   else "differs from the reference: the project's values, or a change to review")
    elif same or (same_text and not path.endswith(".sh")):
        report.add(path, "matching", who, "" if same else "differs only in line endings")
    elif same_text:
        report.add(path, "customised", who, "differs only in line endings, which sh cannot run")
    else:
        local, ours = (hashlib.sha256(d).hexdigest()[:12] for d in (data, reference))
        report.add(path, "customised", who, f"sha256 {local}, reference {ours}")


def check_git_lines(project: Path, path: str, report: Report) -> None:
    try:
        data = read(project, path)
    except Unread as exc:
        report.unread(path, "shared", exc)
        return
    if data is None:
        report.add(path, "absent", "shared")
        return
    lines = data.decode("utf-8", errors="replace").splitlines()
    missing = [line for line in GIT_LINES[path] if line not in lines]
    report.add(path, "shared", "shared", f"missing lines: {', '.join(missing)}" if missing
               else "has Cato's lines", decide=bool(missing))


def check_manifest(project: Path, report: Report) -> None:
    """A row for the manifest, if there is one."""
    try:
        data = read(project, manifest.NAME)
    except Unread as exc:
        report.unread(manifest.NAME, "metadata", exc)
        report.add(manifest.NAME, "uncertain", "metadata", exc.note, decide=True)
        return
    if data is None:
        return
    if report.manifest is None:
        report.add(manifest.NAME, "uncertain", "metadata", "no reference to compare with")
        return
    found = manifest.parse(data)
    if found is None:
        report.add(manifest.NAME, "uncertain", "metadata", "not a valid manifest", decide=True)
    elif (found.get("reference") == report.manifest["reference"]
          and manifest.same_installation(found, report.manifest)):
        report.add(manifest.NAME, "matching", "metadata")
    else:
        report.add(manifest.NAME, "uncertain", "metadata",
                   "does not describe the installation found here", decide=True)


def check_presence(project: Path, path: str, status: str, note: str, report: Report) -> None:
    """Report a path without opening it."""
    try:
        found = kind(project, path)
    except Unread as exc:
        report.unread(path, owner(path), exc)
        return
    report.add(path, status if found else "absent", owner(path), note if found else "")


def list_others(project: Path, reference: str | None, report: Report) -> None:
    """Whatever else is in .claude/ and tooling/. Names only, unless Cato shipped the path."""
    for folder in LISTED:
        try:
            if kind(project, folder) != "dir":
                continue
            names = sorted(os.listdir(project / folder))
        except Unread as exc:
            report.unread(folder, "unknown", exc)
            continue
        except OSError as exc:
            report.unread(folder, "unknown", Unread(f"could not read: {exc.strerror}", error=True))
            continue
        for name in names:
            path = f"{folder}/{name}"
            if name in NOISE or path in report.rows:
                continue
            if path in LOCAL:
                report.add(path, "additional", "project", "local to this machine, not opened")
                continue
            try:
                if kind(project, path) == "dir":
                    if path in LISTED:
                        continue
                    report.add(path, "additional", "unknown", "directory, not listed")
                    continue
                known = bool(git("log", "-1", "--format=%H", "HEAD", "--", path).strip())
                data = read(project, path) if known else None
            except Unread as exc:
                report.unread(path, "unknown", exc)
                continue
            except (OSError, subprocess.CalledProcessError):
                data = None  # no Cato history to ask
            commit = once_shipped(path, data) if data is not None else None
            if commit:
                report.add(path, "uncertain", "unknown", f"same as Cato's file at {commit[:12]}"
                           + (", which this version does not install" if reference else ""))
            elif reference is None:
                report.add(path, "uncertain", "unknown", "no reference to compare with")
            else:
                report.add(path, "additional", "unknown", "not installed by Cato, not opened"
                           if data is None else "Cato once had this path, with other content")


def examine(project: Path) -> tuple[Report, list[str]]:
    report = Report()
    version = declared_version(project, report)
    commit, files, how = find_reference(project, version)

    if commit:
        for path, blob in files.items():
            compare(project, path, git("cat-file", "blob", blob), report)
        report.add(VERSION_FILE, "matching", "metadata")
        for path in GIT_LINES:
            check_git_lines(project, path, report)
        report.manifest = expected_manifest(
            version, commit, files, [p for p, row in report.rows.items() if row[0] == "absent"])
        ours = Counter(status for status, who, _ in report.rows.values() if who == "framework")
        different, unread = ours["customised"] + ours["absent"], ours["uncertain"]
        off = [f"{different} framework file(s) do not match the reference"] if different else []
        off += [f"{unread} not compared"] if unread else []
        provenance = (f"partial - {', '.join(off)}" if off
                      else "verified - every framework file matches the reference")
    else:
        report.codes.add(UNVERIFIED)
        provenance = f"unverified - {how}"
        if version:
            report.add(VERSION_FILE, "uncertain", "metadata", "no reference to compare with")
        for path in ("CLAUDE.md", ".claude/config.md", TEMPLATE, *FRAMEWORK):
            check_presence(project, path, "uncertain", "no reference to compare with", report)
            if report.rows[path][0] == "absent":
                report.add(path, "absent", owner(path),
                           "installed by later versions, this one may never have had it")
        for path in GIT_LINES:
            check_presence(project, path, "shared", "Cato adds lines, not compared", report)
    check_manifest(project, report)
    for path in PROJECT:
        check_presence(project, path, "customised", "the project's content, not opened", report)
    list_others(project, commit, report)

    head = [
        "Cato status (read-only)",
        f"Project: {printable(project.name)}",
        f"Declared version: {version or 'none'}",
        f"Reference: {f'Cato {commit[:12]} ({how})' if commit else 'none'}",
        f"Provenance: {provenance}",
        f"Result: {report.code} - {MEANING[report.code]}",
    ]
    return report, head


def printable(text: str) -> str:
    return "".join(c if c.isprintable() else ascii(c)[1:-1] for c in text)


def render(report: Report, head: list[str]) -> str:
    counts = Counter(status for status, _, _ in report.rows.values())
    head = head + ["Paths: " + ", ".join(f"{k} {counts[k]}" for k in sorted(counts)), ""]
    table = [("STATUS", "OWNER", "PATH", "NOTE")]
    table += [(s, who, printable(p), n) for p, (s, who, n) in sorted(report.rows.items())]
    widths = [max(len(row[i]) for row in table) for i in range(3)]
    body = ["  ".join([*(c.ljust(w) for c, w in zip(row, widths)), row[3]]).rstrip()
            for row in table]
    return "\n".join(head + body)


def adopt(project: Path, report: Report) -> int:
    if report.code != NOTHING:
        print(f"Not adopted, nothing written: {MEANING[report.code]}. See --status.",
              file=sys.stderr)
        for path in dict.fromkeys(report.to_decide):
            print(f"  {printable(path)}: {report.rows[path][2] or report.rows[path][0]}",
                  file=sys.stderr)
        return report.code
    content = report.manifest
    origin = f"Cato {content['version']}, {content['reference'][:12]}"
    if manifest.NAME in report.rows:
        print(f"Already adopted ({origin}). Nothing changed.")
        return NOTHING
    try:
        manifest.create(project, content)
    except OSError as exc:
        print(f"Not adopted: {manifest.NAME} could not be written: {exc.strerror}", file=sys.stderr)
        return READ_ERROR
    print(f"Adopted ({origin}): created {manifest.NAME} and changed nothing else.\n"
          "Commit it in the project.")
    return NOTHING


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="update.sh", allow_abbrev=False,
        description="Show what Cato controls in a project, record it in a manifest, or update it.")
    parser.add_argument("project", help="the project's directory")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--status", action="store_true", help="report only, writes nothing")
    action.add_argument("--adopt", action="store_true",
                        help=f"create {manifest.NAME} if the status is 0, and nothing else")
    action.add_argument("--update", action="store_true",
                        help="show what an update would change; writes nothing without --apply")
    parser.add_argument("--to", metavar="COMMIT|VERSION",
                        help="with --update: the target (default: the last commit of this Cato)")
    parser.add_argument("--keep", metavar="FILE", action="append", default=[],
                        help="with --update: leave this file as the project has it")
    parser.add_argument("--apply", action="store_true", help="with --update and --to: write it")
    args = parser.parse_args(argv)
    if not args.update and (args.to is not None or args.keep or args.apply):
        parser.error("--to, --keep and --apply go with --update")
    if args.apply and args.to is None:
        parser.error("--apply needs --to: the commit that the preview shows")

    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")

    project = Path(args.project)
    if not project.is_dir():
        parser.error("the project is not a directory")
    project = project.resolve()
    if project == ROOT or os.path.lexists(project / "tooling/project_status.py"):
        parser.error("that is a Cato repository, not a project")
    if not any(os.path.lexists(project / p) for p in (VERSION_FILE, ".claude/flow.md")):
        parser.error("Cato is not installed there: no .framework-version or .claude/flow.md")
    try:
        if args.update:
            import project_update  # it imports this module
            return project_update.run(project, args.to, args.keep, args.apply)
        report, head = examine(project)
        if args.adopt:
            return adopt(project, report)
    except Exception as exc:  # noqa: BLE001 - a crash must not exit 1, "needs a decision"
        print(f"update.sh: could not finish: {exc}", file=sys.stderr)
        return READ_ERROR
    print(render(report, head))
    return report.code


if __name__ == "__main__":
    sys.exit(main())
