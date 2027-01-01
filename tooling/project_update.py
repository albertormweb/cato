"""Update of one adopted project (`./update.sh <project> --update`, spec 0007).

Compares, for each file that Cato installs, the base the manifest names, the project and
the target commit. Previews by default. `--apply` writes all of it or nothing, only over
files that the project's Git can bring back, and leaves the manifest for last, so an
interrupted update still knows its base and is finished by running it again. The file that
projects are expected to edit is merged if both sides changed it (spec 0015). It never
commits, never runs anything of the project and never writes through a link.
"""

from __future__ import annotations

import hashlib
import os
import re
import shlex
import signal
import stat
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

import manifest
import project_status as ps

VERSION = re.compile(r"[0-9]{1,6}(\.[0-9]{1,6}){1,3}")
TEMPORARY = ".cato-tmp"
UNKNOWN = ("?",)
MERGED = ".claude/config.md"  # the only one: a rule changed on both sides has to be read
OTHER_STAGED = "other changes are staged, and undoing the update would lose them: commit them first"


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


def executable(commit: str) -> set[str]:
    out = ps.git("ls-tree", "-r", "-z", commit).decode("utf-8")
    return {e.split("\t", 1)[1] for e in out.split("\0") if e.startswith("100755")}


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
        # The installed commit if it has that version; if not, the first one that comes after.
        later = [c for c in commits if base in ps.git("rev-list", c).decode().split()]
        commit = base if base in commits else (later or commits)[0]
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


def merge(ours: bytes, base: bytes, theirs: bytes) -> bytes | None:
    """The three-way merge of a text, or None if both sides changed the same lines."""
    with tempfile.TemporaryDirectory() as folder:
        for name, data in (("ours", ours), ("base", base), ("theirs", theirs)):
            (Path(folder) / name).write_bytes(ps.lf(data))
        found = subprocess.run(["git", "merge-file", "-p", "ours", "base", "theirs"],
                               cwd=folder, capture_output=True)
    return found.stdout if found.returncode == 0 else None


def merged_before(now: bytes, before: bytes, after: bytes) -> bytes | None:
    """If `now` already has the changes of `before` -> `after`, what it was without them. Merging
    it again is not enough to know: next to the project's own lines, Git can add them twice."""
    without = merge(now, after, before)
    if without is None or without == ps.lf(now) or merge(without, before, after) != ps.lf(now):
        return None
    return without


def repeats(both: bytes, now: bytes, after: bytes) -> bool:
    """Whether the merge has a line more times than either side: both had it, in other places."""
    count = [Counter(line for line in ps.lf(text).split(b"\n") if re.search(rb"\w", line))
             for text in (both, now, after)]
    return any(n > max(count[1][line], count[2][line]) for line, n in count[0].items())


# --- what would change ----------------------------------------------------------


class Plan:
    def __init__(self, project: Path, base: str, target: str, keep: list[str]):
        self.project, self.base, self.target = project, base, target
        self.changes: list[tuple[str, bytes | None, bytes | None]] = []  # path, now, new
        self.kept: list[tuple[str, str]] = []  # path, why
        self.stops: list[tuple[str, str]] = []  # path, why
        self.earlier: list[tuple[str, bytes | None]] = []  # done by an interrupted update
        self.merged = False  # MERGED has changes of both sides
        self.failed = False  # something could not be read
        old, new = ps.shipped(base), ps.shipped(target)
        self.runs = executable(target)
        self.new_runs = self.runs - executable(base)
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
            if self.head(path) == UNKNOWN:
                self.stops.append((path, "Git cannot tell what the last commit has, so there would "
                                         "be no way back: commit the project first"))
            elif now is not None and self.committed(path, now) is not True:
                self.stops.append((path, "not committed as it is, so Git could not bring it "
                                         "back: commit it first"))
            elif self.staged(path, None):
                self.stops.append((path, OTHER_STAGED))
        for path, now in self.earlier:
            if self.staged(path, now):
                self.stops.append((path, OTHER_STAGED))
        self.leftovers = [p + TEMPORARY for p in (*{**old, **new}, ps.VERSION_FILE, manifest.NAME)
                          if self.is_file(p + TEMPORARY)]

    def is_file(self, path: str) -> bool:
        """A real file inside the project: not a link, nor reached through one."""
        try:
            return ps.kind(self.project, path) == "file"
        except ps.Unread:
            return False

    def compare(self, path: str, old: str | None, new: str | None, keep: bool) -> None:
        before, after = (None if b is None else ps.git("cat-file", "blob", b) for b in (old, new))
        try:
            now = ps.read(self.project, path)
            if now is None and os.path.lexists(self.project / path):
                raise ps.Unread("another file has that name in other capitals")
            if now is None and any(p.exists() and not p.is_dir()
                                   for p in (self.project / path).parents):
                raise ps.Unread("a file where Cato has a folder")
        except ps.Unread as exc:
            if keep or (old == new and not exc.error):
                self.kept.append((path, exc.note))
            else:
                self.failed |= exc.error
                self.stops.append((path, exc.note if old == new else f"{exc.note}; Cato changed it"))
            return
        text = None if now is None else ps.lf(now)
        both = None
        if (path == MERGED and old != new and not keep and None not in (before, now, after)
                and text not in (ps.lf(before), ps.lf(after))):
            without = merged_before(now, before, after)
            both = text if without is not None else merge(now, before, after)
            if both is not None and without is None and repeats(both, now, after):
                both = None  # the human has to look
            if both is not None:
                self.merged = True
                if without is not None and self.committed(path, now) is False and not self.committed(
                        path, without):  # not what an interrupted update left
                    self.stops.append((path, "not committed as it is: commit it first"))
                    return
                after = both
        if text == (None if after is None else ps.lf(after)):
            if now is not None and path in self.new_runs and not runs(self.project / path):
                if keep:
                    self.kept.append((path, "not updated"))
                else:
                    self.changes.append((path, now, now))
            elif (old != new and self.committed(path, now) is False) or (
                    path in self.new_runs and os.name != "nt" and self.head(path)[:1] == ("100644",)):
                self.earlier.append((path, now))
            return
        same = text == (None if before is None else ps.lf(before))
        if (same or both is not None) and not keep:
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
        elif self.committed(ps.VERSION_FILE, now) is False:
            self.earlier.append((ps.VERSION_FILE, now))
        missing = [p for p in files if ps.owner(p) == "template" and self.absent_after(p)]
        content = ps.expected_manifest(new, self.target, files, missing)
        self.changes.append((manifest.NAME, recorded, manifest.render(content)))

    def absent_after(self, path: str) -> bool:
        for changed, _, new in self.changes:
            if changed == path:
                return new is None
        return not os.path.lexists(self.project / path)

    def ask_git(self, *args: str) -> list[str] | None:
        """Entries that the project's Git lists, or None if it fails. Only names of objects are
        read, never the objects of files: in a partial clone, Git would fetch them with whatever
        the project configures. The two variables stop that for folders too, in new and in old
        versions of Git."""
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="none")
        try:
            found = subprocess.run(["git", "-C", str(self.project), "-c", "core.fsmonitor=false",
                                    "--literal-pathspecs", *args], env=env, capture_output=True)
        except OSError:
            return None
        if found.returncode:
            return None
        return [entry for entry in found.stdout.decode("utf-8", "replace").split("\0") if entry]

    def head(self, path: str) -> tuple[str, ...]:
        """(mode, object) in the last commit; () if it is not there; UNKNOWN if it cannot be told."""
        found = self.ask_git("ls-tree", "-z", "HEAD", "--", path)
        if found is None:
            return UNKNOWN
        return tuple(found[0].split("\t", 1)[0].split()[::2]) if found else ()

    def committed(self, path: str, now: bytes | None) -> bool | None:
        """Whether the last commit has this content, or no such file for None. None if it cannot
        be told."""
        head = self.head(path)
        if head == UNKNOWN:
            return None
        return head[1] in names(now, len(head[1])) if head else now is None

    def staged(self, path: str, now: bytes | None) -> bool:
        """Whether Git's index has something for this path that is neither in the last commit
        nor, for what an interrupted update did, on disk. Going back would lose it."""
        head, found = self.head(path), self.ask_git("ls-files", "-s", "-z", "--", path)
        if found is None:
            return True
        if not found:
            return bool(head) and (path, now) not in self.earlier
        mode, name, _ = found[0].split("\t", 1)[0].split()
        return len(found) > 1 or not ((mode, name) == head or name in names(now, len(name)))

    @property
    def code(self) -> int:
        return ps.READ_ERROR if self.failed else ps.DECIDE if self.stops else ps.NOTHING


def names(data: bytes | None, length: int) -> set[str]:
    """The names Git gives to this content, whatever its line endings."""
    if data is None:
        return set()
    kind, text = hashlib.sha256 if length == 64 else hashlib.sha1, ps.lf(data)
    return {kind(b"blob %d\0" % len(d) + d).hexdigest()
            for d in (data, text, text.replace(b"\n", b"\r\n"))}


# --- writing --------------------------------------------------------------------


def runs(path: Path) -> bool:
    return os.name == "nt" or bool(os.stat(path).st_mode & 0o100)


def write(path: Path, data: bytes, mode: int | None, run: bool = False) -> None:
    """Replace the file in one step, mode included. Without a mode, the system's default."""
    temporary = path.with_name(path.name + TEMPORARY)
    if os.path.lexists(temporary):  # left by a power cut
        os.unlink(temporary)
    try:
        with open(temporary, "xb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        if mode is None:
            mode = stat.S_IMODE(os.stat(temporary).st_mode)
        if run:  # for whoever can read it
            mode |= (mode & 0o444) >> 2
        os.chmod(temporary, mode)
        os.replace(temporary, path)
    except BaseException:
        if os.path.lexists(temporary):
            os.unlink(temporary)
        raise


def apply(plan: Plan) -> None:
    """All the changes, or none: whatever fails, what was written is put back."""
    done: list[tuple[str, bytes | None, bytes | None, int | None]] = []
    folders: list[Path] = []
    path = ""
    try:
        for path, now, new in plan.changes:
            target = plan.project / path
            if ps.read(plan.project, path) != now:
                raise OSError(0, "it changed while the update was running")
            mode = None if now is None else stat.S_IMODE(os.stat(target).st_mode)
            for folder in reversed([p for p in target.parents if not p.exists()]):
                folders.append(folder)
                os.mkdir(folder)
            done.append((path, now, new, mode))
            if new is None:
                os.unlink(target)
            else:
                write(target, new, mode, run=path in (plan.runs if now is None else plan.new_runs))
        signal.signal(signal.SIGINT, signal.SIG_IGN)  # it is done: only the explanation is left
    except BaseException as exc:  # Ctrl-C too
        lost, edited = undo(plan.project, done, folders)
        end = "Everything is as it was." if not lost + edited else "The rest is as it was."
        if edited:
            end += f" Changed by someone else meanwhile, and left alone: {', '.join(edited)}."
        if lost:
            end += f" These could not be put back, use Git: {', '.join(lost)}."
        raise Refused(ps.READ_ERROR, f"{ps.printable(path)}: {reason(exc)}. {end}") from exc


def reason(exc: BaseException) -> str:
    if isinstance(exc, KeyboardInterrupt):
        return "interrupted"
    return getattr(exc, "strerror", None) or str(exc) or type(exc).__name__


def undo(project: Path, done: list, folders: list[Path]) -> tuple[list[str], list[str]]:
    """Put back what the update wrote. Returns what could not be, and what is not ours to touch
    because it holds neither what was there nor what the update wrote."""
    signal.signal(signal.SIGINT, signal.SIG_IGN)  # a second Ctrl-C must not cut this short
    lost: list[str] = []
    edited: list[str] = []
    for path, before, written, mode in reversed(done):
        target = project / path
        try:
            found = ps.read(project, path)
            if found not in (before, written):
                edited.append(ps.printable(path))
            elif before is None:
                if found is not None:
                    os.unlink(target)
            elif found != before or stat.S_IMODE(os.stat(target).st_mode) != mode:
                write(target, before, mode)
        except ps.Unread as exc:
            (lost if exc.error else edited).append(ps.printable(path))
        except OSError:
            lost.append(ps.printable(path))
    for folder in reversed(folders):
        try:
            os.rmdir(folder)
        except OSError:
            pass  # something else is in it now
    return lost, edited


def clean(plan: Plan) -> None:
    """Remove the temporary files that an interrupted update left."""
    for path in plan.leftovers:
        if plan.is_file(path):
            try:
                os.unlink(plan.project / path)
            except OSError:
                print(f"Delete by hand, left by an interrupted update: {ps.printable(path)}")


# --- the command ----------------------------------------------------------------


def show(plan: Plan, applied: bool) -> None:
    old, new = version_at(plan.base), version_at(plan.target)
    print("Cato update" + ("" if applied else " (preview, nothing written)"))
    print(f"Project: {ps.printable(plan.project.name)}")
    print(f"From: Cato {old}, {plan.base}\nTo:   Cato {new}, {plan.target}\n")
    for path, now, data in plan.changes:
        both = path == MERGED and plan.merged
        word = "add" if now is None else "remove" if data is None else "merge" if both else "update"
        print(f"  {word:8}{ps.printable(path)}" + ("  (Cato's changes and the project's)" if both else ""))
    for path, _ in plan.earlier:
        print(f"  {'done':8}{ps.printable(path)}  (as in the target already, not committed)")
    for path, why in plan.kept:
        print(f"  {'keep':8}{ps.printable(path)}  ({why})")
    for path, why in plan.stops:
        print(f"  {'STOP':8}{ps.printable(path)}  ({why})")
    if not applied:
        show_leftovers(plan)
    if plan.claude_md:
        print("\nCato changed its CLAUDE.md. Yours is not edited: see what changed, and add by "
              f"hand what applies.\n  {diff(plan)} CLAUDE.md")


def show_leftovers(plan: Plan) -> None:
    if plan.leftovers:
        print("\nLeft by an interrupted update, --apply removes them: "
              + ", ".join(map(ps.printable, plan.leftovers)))


def diff(plan: Plan) -> str:
    return (f"git -C {shlex.quote(ps.ROOT.as_posix())} diff {plan.base[:12]} {plan.target[:12]} --")


def undo_advice(plan: Plan) -> str:
    """How to go back, for this run and for an interrupted one before it."""
    touched = [(p, now) for p, now, _ in plan.changes] + plan.earlier
    back = [p for p, _ in touched if plan.committed(p, None) is False]
    added = [p for p, _ in touched if p not in back]
    text = "\nTo undo it before that, in the project:\n  git checkout HEAD -- "
    text += " ".join(map(shlex.quote, back))
    if added:  # out of the index too, in case they were staged to review them
        text += "\n  git rm -q -f --cached --ignore-unmatch -- " + " ".join(map(shlex.quote, added))
        text += f"\n  delete: {', '.join(added)}"
    return text


def run(project: Path, wanted: str | None, keep: list[str], write_it: bool) -> int:
    try:
        base = find_base(project)
        plan = Plan(project, base, find_target(wanted, base), keep)
        if not plan.changes and not plan.stops:
            print(f"Up to date: Cato {version_at(base)}, {base}. Nothing changed.")
            clean(plan) if write_it else show_leftovers(plan)
            return ps.NOTHING
        if write_it and not plan.stops:
            apply(plan)
            clean(plan)
    except Refused as exc:
        print(f"Not updated: {exc}", file=sys.stderr)
        return exc.code
    except KeyboardInterrupt:
        print("Not updated: interrupted. Nothing was written.", file=sys.stderr)
        return ps.READ_ERROR
    show(plan, applied=write_it and not plan.stops)
    if plan.stops:
        print("\nNot updated, nothing written: " + ", ".join(ps.printable(p) for p, _ in plan.stops)
              + ".\nCommit what is not committed. If both sides changed a file, settle it by hand, "
              "commit it and\nrepeat with --keep <file>, which leaves it as it is.", file=sys.stderr)
        return plan.code
    if write_it:
        print("\nUpdated, not committed. Now run the project's check, review the changes and commit "
              "them." + undo_advice(plan))
        return ps.NOTHING
    command = [(ps.ROOT / "update.sh").as_posix(), project.as_posix(), "--update", "--to", plan.target]
    for path in keep:
        command += ["--keep", path]
    print(f"\nTo see the changes:\n  {diff(plan)} <file>\n"
          f"To apply them:\n  {' '.join(map(shlex.quote, command))} --apply")
    return ps.NOTHING
