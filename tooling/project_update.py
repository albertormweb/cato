"""Update of one adopted project (`./update.sh <project> --update`, spec 0007).

Compares, for each file that Cato installs, the base the manifest names, the project and
the target commit. Previews by default. `--apply` writes all of it or nothing, only over
files that the project's Git can bring back, and leaves the manifest for last, so an
interrupted update still knows its base and is finished by running it again. It never
commits, never runs anything of the project and never writes through a link.
"""

from __future__ import annotations

import os
import re
import shlex
import stat
import subprocess
import sys
from pathlib import Path

import manifest
import project_status as ps

VERSION = re.compile(r"[0-9]{1,6}(\.[0-9]{1,6}){1,3}")
TEMPORARY = ".cato-tmp"


class Refused(Exception):
    """The update cannot start; `code` is the exit code."""

    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code


# --- the two ends ---------------------------------------------------------------


def blob(commit: str, path: str) -> bytes:
    return ps.git("cat-file", "blob", f"{commit}:{path}")


def version_at(commit: str) -> str:
    return blob(commit, ps.VERSION_FILE).decode().strip()


def find_base(project: Path) -> str:
    """The installed commit, from the manifest, if Cato's history confirms it."""
    try:
        found = manifest.parse(ps.read(project, manifest.NAME) or b"")
    except ps.Unread as exc:
        raise Refused(ps.READ_ERROR if exc.error else ps.UNVERIFIED,
                      f"{manifest.NAME}: {exc.note}") from exc
    version = found.get("version") if found else None
    commit = None
    if isinstance(version, str) and VERSION.fullmatch(version):
        commit = ps.adopted_reference(project, version, ps.commits_declaring(version))
    if commit is None:
        raise Refused(ps.UNVERIFIED, f"the installed base is not verified: {manifest.NAME} is "
                      "missing, or Cato's history does not confirm it. See --status and --adopt.")
    return commit


def find_target(wanted: str | None, base: str) -> str:
    history = ps.git("rev-list", "HEAD").decode().split()
    if wanted is None:
        commit = history[0]
    elif VERSION.fullmatch(wanted):
        commits = ps.commits_declaring(wanted)
        if not commits:
            raise Refused(ps.USAGE, f"no commit in this Cato declares version {wanted}")
        if len({tuple(sorted(ps.shipped(c).items())) for c in commits}) > 1:
            raise Refused(ps.USAGE, f"version {wanted} has several contents: name a commit")
        commit = commits[0]
    else:
        found = [c for c in history if re.fullmatch(r"[0-9a-f]{7,40}", wanted)
                 and c.startswith(wanted)]
        if len(found) != 1:
            raise Refused(ps.USAGE, f"--to {ps.printable(wanted)}: not a version, or a commit "
                          "(7 digits or more) in the history of this Cato")
        commit = found[0]
    if base not in ps.git("rev-list", commit).decode().split():
        older = commit in ps.git("rev-list", base).decode().split()
        raise Refused(ps.USAGE, f"the target {commit[:12]} "
                      + ("is older than" if older else "does not come after")
                      + f" the installed base {base[:12]}")
    if not VERSION.fullmatch(version_at(commit)):
        raise Refused(ps.USAGE, f"the target {commit[:12]} declares no usable version")
    return commit


# --- what would change ----------------------------------------------------------


class Plan:
    def __init__(self, project: Path, base: str, target: str, keep: list[str]):
        self.project, self.base, self.target = project, base, target
        self.changes: list[tuple[str, bytes | None, bytes | None]] = []  # path, now, new
        self.kept: list[tuple[str, str]] = []  # path, why
        self.stops: list[tuple[str, str]] = []  # path, why
        self.failed = False  # something could not be read
        old, new = ps.shipped(base), ps.shipped(target)
        self.claude_md = old.get("CLAUDE.md") != new.get("CLAUDE.md")

        unknown = [p for p in keep if p == "CLAUDE.md" or p not in {**old, **new}]
        if unknown:
            raise Refused(ps.USAGE, "--keep: not a file that Cato updates: "
                          + ", ".join(map(ps.printable, unknown)))
        for path in sorted({**old, **new}):
            if path != "CLAUDE.md":
                self.compare(path, old.get(path), new.get(path), path in keep)

        if old != new or version_at(base) != version_at(target):
            self.finish(new)
        for path, now, _ in self.changes:
            if now is not None and not self.in_git(path, now):
                self.stops.append((path, "not committed as it is, so Git could not bring it "
                                         "back: commit it first"))

    def compare(self, path: str, old: str | None, new: str | None, keep: bool) -> None:
        before, after = (None if b is None else ps.git("cat-file", "blob", b) for b in (old, new))
        try:
            now = ps.read(self.project, path)
            if now is None and os.path.lexists(self.project / path):
                raise ps.Unread("another file has that name in other capitals")
        except ps.Unread as exc:
            if old == new or keep:
                self.kept.append((path, exc.note))
            else:
                self.failed |= exc.error
                self.stops.append((path, f"{exc.note}; Cato changed it"))
            return
        text = None if now is None else ps.lf(now)
        if text == (None if after is None else ps.lf(after)):
            return
        same = text == (None if before is None else ps.lf(before))
        if same and not keep:
            self.changes.append((path, now, after))
        elif old == new or keep or ps.owner(path) == "template":
            self.kept.append((path, "absent, and left so" if now is None
                              else "not updated" if same else "the project's version"))
        else:
            self.stops.append((path, "changed by the project and by Cato"
                               if now is not None else "deleted by the project, changed by Cato"))

    def finish(self, files: dict[str, str]) -> None:
        """The version file and the manifest, in this order and after everything else."""
        try:
            now = ps.read(self.project, ps.VERSION_FILE)
            recorded = ps.read(self.project, manifest.NAME)
        except ps.Unread as exc:
            self.failed |= exc.error
            self.stops.append((ps.VERSION_FILE, exc.note))
            return
        declared = None if now is None else now.decode("utf-8", errors="replace").strip()
        new = version_at(self.target)
        if declared not in (version_at(self.base), new):
            self.stops.append((ps.VERSION_FILE, "does not declare the version in the manifest"))
        elif declared != new:
            self.changes.append((ps.VERSION_FILE, now, blob(self.target, ps.VERSION_FILE)))
        missing = [p for p in files if ps.owner(p) == "template" and self.absent_after(p)]
        content = ps.expected_manifest(new, self.target, files, missing)
        self.changes.append((manifest.NAME, recorded, manifest.render(content)))

    def absent_after(self, path: str) -> bool:
        for changed, _, new in self.changes:
            if changed == path:
                return new is None
        return not os.path.lexists(self.project / path)

    def in_git(self, path: str, now: bytes) -> bool:
        """Whether the project's last commit has this content. Reads objects only: no
        filter, hook or monitor that the project configures is run."""
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        try:
            found = subprocess.run(["git", "-C", str(self.project), "cat-file", "blob",
                                    f"HEAD:./{path}"], env=env, capture_output=True)
        except OSError:
            return False
        return found.returncode == 0 and ps.lf(found.stdout) == ps.lf(now)

    @property
    def code(self) -> int:
        return ps.READ_ERROR if self.failed else ps.DECIDE if self.stops else ps.NOTHING


# --- writing --------------------------------------------------------------------


def write(path: Path, data: bytes, mode: int | None) -> None:
    """Replace the file in one step. Without a mode, the system's default for a new file."""
    temporary = path.with_name(path.name + TEMPORARY)
    if os.path.lexists(temporary):  # left by a power cut
        os.unlink(temporary)
    try:
        with open(temporary, "xb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        if mode is not None:
            os.chmod(temporary, mode)
        os.replace(temporary, path)
    except BaseException:
        if os.path.lexists(temporary):
            os.unlink(temporary)
        raise


def executable(commit: str, path: str) -> bool:
    return ps.git("ls-tree", commit, "--", path).startswith(b"100755")


def apply(plan: Plan) -> None:
    """All the changes, or none: whatever fails, what was written is put back."""
    done: list[tuple[Path, bytes | None, int | None]] = []
    folders: list[Path] = []
    path = ""
    try:
        for path, now, new in plan.changes:
            target = plan.project / path
            if ps.read(plan.project, path) != now:
                raise OSError(0, "it changed while the update was running")
            mode = None if now is None else stat.S_IMODE(os.stat(target).st_mode)
            if new is None:
                done.append((target, now, mode))
                os.unlink(target)
                continue
            for folder in reversed([p for p in target.parents if not p.exists()]):
                os.mkdir(folder)
                folders.append(folder)
            done.append((target, now, mode))
            write(target, new, mode)
            if now is None and executable(plan.target, path):
                os.chmod(target, os.stat(target).st_mode | 0o111)
    except BaseException as exc:
        lost = undo(plan.project, done, folders)
        if lost:
            raise Refused(ps.READ_ERROR, f"{path}: {reason(exc)}. These could not be put back, use "
                          f"Git: {', '.join(lost)}") from exc
        if isinstance(exc, (OSError, ps.Unread)):
            raise Refused(ps.READ_ERROR, f"{path}: {reason(exc)}. Everything is as it was.") from exc
        raise


def reason(exc: BaseException) -> str:
    return getattr(exc, "strerror", None) or str(exc) or type(exc).__name__


def undo(project: Path, done: list, folders: list[Path]) -> list[str]:
    lost = []
    for target, before, mode in reversed(done):
        try:
            if before is None:
                if os.path.lexists(target):
                    os.unlink(target)
            elif not target.exists() or target.read_bytes() != before:
                write(target, before, mode)
        except OSError:
            lost.append(ps.printable(target.relative_to(project).as_posix()))
    for folder in reversed(folders):
        try:
            os.rmdir(folder)
        except OSError:
            pass  # something else is in it now
    return lost


# --- the command ----------------------------------------------------------------


def show(plan: Plan, applied: bool) -> None:
    old, new = version_at(plan.base), version_at(plan.target)
    print("Cato update" + ("" if applied else " (preview, nothing written)"))
    print(f"Project: {ps.printable(plan.project.name)}")
    print(f"From: Cato {old}, {plan.base}\nTo:   Cato {new}, {plan.target}\n")
    for path, now, data in plan.changes:
        word = "add" if now is None else "remove" if data is None else "update"
        print(f"  {word:8}{ps.printable(path)}")
    for path, why in plan.kept:
        print(f"  {'keep':8}{ps.printable(path)}  ({why})")
    for path, why in plan.stops:
        print(f"  {'STOP':8}{ps.printable(path)}  ({why})")
    if plan.claude_md:
        print("\nCato changed its CLAUDE.md. Yours is not edited: see what changed, and add by "
              f"hand what applies.\n  In Cato: git diff {plan.base[:12]} {plan.target[:12]} "
              "-- CLAUDE.md")


def run(project: Path, given: str, wanted: str | None, keep: list[str], write_it: bool) -> int:
    try:
        base = find_base(project)
        plan = Plan(project, base, find_target(wanted, base), keep)
        if not plan.changes and not plan.stops:
            print(f"Up to date: Cato {version_at(base)}, {base}. Nothing changed.")
            return ps.NOTHING
        if write_it and not plan.stops:
            apply(plan)
    except Refused as exc:
        print(f"Not updated: {exc}", file=sys.stderr)
        return exc.code
    show(plan, applied=write_it and not plan.stops)
    if plan.stops:
        print("\nNot updated, nothing written: " + ", ".join(ps.printable(p) for p, _ in plan.stops)
              + ".\nCommit what is not committed. If both sides changed a file, settle it by hand, "
              "commit it and\nrepeat with --keep <file>, which leaves it as it is.", file=sys.stderr)
        return plan.code
    if write_it:
        print("\nUpdated, not committed. Now run the project's check, review the changes and commit "
              "them.\nTo undo it before that: git checkout HEAD -- <file> for what was updated or "
              "removed, and\ndelete what was added.")
        return ps.NOTHING
    command = ["./update.sh", given, "--update", "--to", plan.target]
    for path in keep:
        command += ["--keep", path]
    print(f"\nTo see the changes, in Cato: git diff {plan.base[:12]} {plan.target[:12]} -- <file>\n"
          f"To apply them: {ps.printable(' '.join(map(shlex.quote, command)))} --apply")
    return ps.NOTHING
