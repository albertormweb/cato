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
    python tooling/check.py --close 0007   # run it, and say from the spec, the log, the human
                                      # ledger and Git what the task of that spec lacks to close

As a Stop hook it blocks the end of the turn (exit 2, reason on stderr) while
the check fails. It checks the folder where the session works, which can be a worktree
of the project (`cwd` in the hook's input), never another repository. It skips the run
when the working tree (the content of new files included, ignored files not) is the same
as at the last pass, and stops blocking after `MAX_BLOCKS` consecutive blocks so a broken
environment cannot trap the session. Then it tells the human, records FAIL in
`.claude/.check-state.json`, and blocks again only in a new turn that changed the tree.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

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


def git_out(root: Path, *args: str) -> str | None:
    """What Git prints, or None if it fails. Paths are decoded as the system names files, not with
    the locale: on Windows an accent in the path would otherwise change it."""
    try:
        done = subprocess.run(["git", *args], cwd=root, capture_output=True)
    except (OSError, ValueError):
        return None
    return os.fsdecode(done.stdout) if done.returncode == 0 else None


def work_folder(root: Path, cwd: object) -> Path:
    """The project's folder in the worktree where the session works, or `root`. Only for the same
    repository: the command of another one must not run."""
    if not isinstance(cwd, str) or not cwd:
        return root
    common = [git_out(Path(f), "rev-parse", "--git-common-dir") for f in (root, cwd)]
    top, prefix = git_out(Path(cwd), "rev-parse", "--show-toplevel"), git_out(root, "rev-parse", "--show-prefix")
    if None in (*common, top, prefix):
        return root
    ours, theirs = ((Path(f) / c.rstrip("\n")).resolve() for f, c in zip((root, cwd), common))
    found = Path(top.rstrip("\n")) / prefix.rstrip("\n")
    return found.resolve() if ours == theirs and (found / ".claude" / "check.json").is_file() else root


def give_up(root: Path) -> int:
    """Let the turn end, and tell the human: nobody sees the stderr of a hook that exits 0."""
    print(json.dumps({"systemMessage": f"Cato: the project check still fails in {root}. After "
                      f"{MAX_BLOCKS} blocks the turn was let end. The task is not done."}))
    return 0


def hook(root: Path, new_turn: bool = False) -> int:
    key = tree_key(root)
    state = read_state(root)
    if key and state.get("last_pass") == key:
        if state.get("blocks"):  # back to a tree that passed: the next failure is a new one
            write_state(root, {"last_pass": key, "blocks": 0, "result": "PASS"})
        return 0
    blocks = int(state.get("blocks", 0))
    if key and state.get("last_fail") == key:
        if blocks > MAX_BLOCKS:  # nothing changed since it gave up
            return give_up(root)
    elif new_turn and key:
        blocks = 0
    passed, out = run_check(root)
    if passed is None:
        return 0
    if passed:
        write_state(root, {"last_pass": pass_key(root, key), "blocks": 0, "result": "PASS"})
        return 0
    blocks += 1
    # The tree after the run: a check that writes a report must not look like a change of code.
    write_state(root, {"last_pass": state.get("last_pass"), "last_fail": tree_key(root),
                       "blocks": blocks, "result": "FAIL"})
    if blocks > MAX_BLOCKS:
        return give_up(root)
    print(f"Project check failed in {root}. Fix it before ending the turn.\n" + out, file=sys.stderr)
    return 2


# --- closing a task (spec 0017) ---------------------------------------------------

# A report in memory/agent-log.md, as flow.md says to write it. stats.py reads it with this too.
HEADING = re.compile(
    r"^###\s+(?P<date>\S+?),\s+(?P<subject>.+),\s+(?P<role>reviewer|auditor)"
    r"(?:\s+\(round\s+(?P<round>\d+)\))?,\s+(?P<range>\S+)\s*$"
)
# A defect found after the task was closed (spec 0018).
DEFECT = re.compile(r"^###\s+(?P<date>\d{4}-\d\d-\d\d),\s+(?P<subject>specs?\s+\d{4}(?:(?:,|\s+and)\s+\d{4})*),\s+"
                    r"defect\s+\((?P<severity>high|medium|low)\),\s+(?P<commit>\S+)\s*$")
DATED = re.compile(r"^#{2,4}\s+(\d{4}-\d\d-\d\d|specs?\s+\d{4})\b", re.I)
FINDINGS = re.compile(r"^findings:\s*high=(\d+)\s+medium=(\d+)\s+low=(\d+)\s*$")
STATUS = re.compile(r"^status:\s*(PASS|FAIL|BLOCKED)\b")
AGENT = re.compile(r"^agent:\s*(\w+)")
ITEM = re.compile(r"^\s{0,3}([-*]|\d+\.)\s")
TEST_FILE = re.compile(r"(^|/)(tests?|__tests__)/|(^|/)test_[^/]*\.py$|_test\.py$|\.(test|spec)\.[^/]+$")


def task_key(subject: str) -> str:
    """'spec 0001' -> '0001'; 'specs 0004 and 0005' -> '0004+0005'; else the subject."""
    numbers = re.findall(r"\b(\d{4})\b", subject)
    if subject.lstrip().lower().startswith("spec") and numbers:
        return "+".join(numbers)
    return subject.strip()


def read_reports(text: str) -> tuple[list[dict], list[str]]:
    """The reports of the log, and the dated headings that could not be read."""
    reports: list[dict] = []
    unread: list[str] = []
    current: dict | None = None
    for line in text.splitlines():
        head = HEADING.match(line)
        if head:
            current = {"key": task_key(head["subject"]), "role": head["role"], "range": head["range"],
                       "date": head["date"], "round": head["round"], "agent": None, "status": None, "findings": None, "body": []}
            reports.append(current)
        elif DEFECT.match(line):
            current = None
        elif DATED.match(line):
            unread.append(line.lstrip("# ").rstrip())
            current = None
        elif current is not None:
            current["body"].append(line)
            for name, pattern in (("agent", AGENT), ("status", STATUS)):
                found = pattern.match(line.strip())
                if found and current[name] is None:
                    current[name] = found[1]
            found = FINDINGS.match(line.strip())
            if found and current["findings"] is None:
                current["findings"] = tuple(int(n) for n in found.groups())
    return reports, unread


def front_matter(spec: Path) -> dict[str, str]:
    front = re.match(r"---\r?\n(.*?)\n---", spec.read_text(encoding="utf-8-sig", errors="replace"), re.S)
    return {k: v.strip() for k, v in re.findall(r"^(\w+):(.*?)(?:[ \t]+#.*)?[ \t\r]*$", front[1] if front else "", re.M)}


# Documents that give orders to agents, and what a document in docs/, specs/ or memory/ is made of.
ORDERS = ("claude.md", "claude.local.md", "agents.md", "gemini.md", "skill.md", "copilot-instructions.md")
READ = (".md", ".txt", ".rst", ".adoc", ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".pdf", ".csv", ".jsonl")


def kind(path: str) -> str:
    """What a change after the approval means (spec 0022): "document" can change; "test" is listed; "orders" (it
    changes what agents, the deployment or a script do) needs a later reviewer; "application", the last check of
    the task's size. The rules in .claude/ and the scripts in tooling/ decide what "approved" means: application."""
    file = PurePosixPath(path)
    top, name, suffix = file.parts[0], file.name.lower(), file.suffix.lower()
    if top == ".claude":
        return "test" if TEST_FILE.search(path) else "application"
    if name in ORDERS:
        return "orders"
    if top == ".github":
        template = "ISSUE_TEMPLATE" in file.parts or (suffix == ".md" and len(file.parts) == 2)
        return "document" if template else "orders"
    if top in ("docs", "specs", "memory"):
        return "document" if suffix in READ else "orders"
    if path in (".gitignore", ".gitattributes", ".framework-version", ".cato-manifest.json"):
        return "document"
    if TEST_FILE.search(path):
        return "test"
    if suffix == ".md":
        return "document" if len(file.parts) == 1 or file.stem.lower() in ("readme", "changelog") else "orders"
    return "application"


def split(names: str | None) -> set[str]:
    return {f.strip("\n") for f in (names or "").split("\0")} - {""}


def changed_since(root: Path, head: str) -> tuple[set[str], set[str], bool] | None:
    """(files whose content is not the one at `head`, those that only a merge brought, whether HEAD contains
    `head`), or None if `head` is not a commit here. What was done on top of `head` counts, also in a side branch
    or inside a merge; what a merge brings from elsewhere, joined by Git alone, does not."""
    if not re.fullmatch(r"[0-9a-f]{7,40}", head) or git_out(root, "cat-file", "-e", f"{head}^{{commit}}") is None:
        return None
    names = ("--name-only", "--no-renames", "--relative", "-z")
    differ = split(git_out(root, "diff", *names, head, "HEAD", "--", "."))
    if git_out(root, "merge-base", "--is-ancestor", head, "HEAD") is None:
        return differ, set(), False
    ours = git_out(root, "log", "--ancestry-path", "--remerge-diff", "--format=", *names, f"{head}..HEAD", "--", ".")
    # Git cannot tell in a merge of three or more branches, nor in any before 2.35: then everything counts.
    several = git_out(root, "rev-list", "--min-parents=3", "--count", f"{head}..HEAD") != "0\n"
    brought = set() if ours is None or several else differ - split(ours)
    return differ - brought, brought, True


def deleted_tests(root: Path, head: str) -> set[str]:
    """Test files of `head` that are gone, or that were renamed to something that is not a test, or not of its type."""
    fields = (git_out(root, "diff", "--name-status", "--find-renames", "--diff-filter=DR", "--relative", "-z", head,
                      "HEAD", "--", ".") or "").split("\0")
    gone = set()
    while len(fields) > 1:
        letter, old = fields.pop(0), fields.pop(0)
        new = fields.pop(0) if letter.startswith("R") else None
        if TEST_FILE.search(old) and not (new and TEST_FILE.search(new) and Path(new).suffix == Path(old).suffix):
            gone.add(old)
    return gone


def find_entry(root: Path, entry: str) -> tuple[Path | None, str]:
    """(the ledger that has the entry, "") or (None, why). In a worktree the hooks may have
    written this folder's ledger or the main checkout's."""
    import human_ledger  # it is next to this file, in projects too

    common = git_out(root, "rev-parse", "--path-format=absolute", "--git-common-dir") or ""
    prefix = (git_out(root, "rev-parse", "--show-prefix") or "").strip()
    folders = [root, *([Path(common.strip()).parent / prefix] if common.strip() else [])]
    why = f"{entry} is in no human ledger"
    for path in dict.fromkeys((f / human_ledger.LEDGER_REL).resolve() for f in folders):
        try:
            problems = human_ledger.verify(path)
        except (AttributeError, OSError, ValueError) as exc:
            problems = [f"it cannot be read ({exc})"]
        if problems:
            why = f"the human ledger {path} fails verification: {problems[0]}"
        elif human_ledger.get(entry, path):
            return path, ""
    return None, why


def close(root: Path, number: str) -> int:
    """Say from the record whether a task can be closed. It does not judge the reports."""
    specs = sorted((root / "specs").glob(f"{number}-*.md")) if re.fullmatch(r"\d{4}", number) else []
    if len(specs) != 1:
        print(f"--close needs the number of one spec, such as 0007; found {len(specs)} for {number!r}",
              file=sys.stderr)
        return 2
    missing: list[str] = []
    notes: list[str] = []
    fields = front_matter(specs[0])
    size = fields.get("size", "")
    if size not in ("S", "M", "L"):
        missing.append("the spec has no size: S, M or L")
    audited = size != "S"

    passed, out = by_hand(root)
    if passed is None:
        missing.append("the project check has no command in .claude/check.json: nothing was verified")
    elif not passed:
        missing.append("the project check fails:\n" + out)
    ledger_file = (git_out(root, "rev-parse", "--show-prefix") or "").strip() + "memory/human-ledger.jsonl"
    changed = [entry[3:] for entry in (git_out(root, "status", "--porcelain", "--untracked-files=normal", "--no-renames", "-z", "--",
                                               ".") or "").split("\0") if entry and entry[3:] != ledger_file]  # the hooks write that one at any time
    if changed:
        missing.append(f"there are {len(changed)} files to commit, such as {changed[0]}")

    log = root / "memory" / "agent-log.md"
    reports, unread = read_reports(log.read_text(encoding="utf-8", errors="replace") if log.exists() else "")
    reports = [r for r in reports if number in r["key"].split("+")]
    missing += [f"a report of the log cannot be read, its heading is not as flow.md says: {h}"
                for h in unread if re.search(rf"\b{number}\b", re.sub(r"\S+\.\.\S+", "", h))]  # not in its commits
    missing += [f"there are two HANDOFF under the heading of the {r['role']} report {r['range']}: each needs its own"
                for r in reports if sum(line.startswith("## HANDOFF") for line in r["body"]) > 1]
    last = {r["role"]: r for r in reports}
    accepted = re.search(r"\bHL-\d+\b", fields.get("accepted", ""))
    for role in ("reviewer", "auditor") if audited else ("reviewer",):
        report = last.get(role)
        if report is None:
            missing.append(f"there is no {role} report in memory/agent-log.md")
        elif report["agent"] != role or report["status"] is None or report["findings"] is None:
            missing.append(f"the last {role} report is incomplete: it needs agent, status and findings")
        elif report["status"] == "PASS" and any(report["findings"][:2]):
            missing.append(f"the last {role} report contradicts itself: PASS with high or medium findings")
        elif report["status"] != "PASS" and not (
                role == "auditor" and report["status"] == "FAIL" and accepted):
            missing.append(f"the last {role} report is {report['status']}"
                           + (", and no `accepted: HL-<n>` in the spec" if role == "auditor" else ""))

    if not audited and "auditor" in last and last["auditor"]["status"] != "PASS" and not (
            last["auditor"]["status"] == "FAIL" and accepted):
        missing.append("the auditor did not approve this task, although its size is now S")

    approved = re.fullmatch(r"APPROVED \((.*HL-\d+.*)\)", fields.get("status", ""))
    if audited and not approved:
        missing.append(f"the spec is not APPROVED (HL-<n>): {fields.get('status') or 'no status'}")
    cited = re.findall(r"\bHL-\d+\b", (approved[1] if approved else "") + " " + fields.get("accepted", ""))
    for entry in dict.fromkeys(cited):
        ledger, why = find_entry(root, entry)
        if ledger:
            notes.append(f"{entry} is in {ledger}")
        else:
            missing.append(why)

    if size == "L":
        for report in reports:
            text = "\n".join(report["body"])
            counts = [re.search(rf"\b{kind}-only=(\d+)", text) for kind in ("text", "test")]
            items = sum(1 for line in text.partition("next_action:")[2].splitlines() if ITEM.match(line))
            if not all(counts):
                missing.append(f"the {report['role']} report {report['range']} lacks text-only=<n> or test-only=<n>")
            elif items < sum(int(c[1]) for c in counts if c):
                missing.append(f"the {report['role']} report {report['range']} counts more text-only and "
                               f"test-only findings than the {items} copied below it")

    final = last.get("auditor" if audited else "reviewer")
    if final:
        head = final["range"].rpartition("..")[2]
        since = changed_since(root, head)
        if since is None:
            missing.append(f"the last {final['role']} report must name a commit of this repository, not {head!r}")
        else:
            changed, brought, contained = since
            gone = deleted_tests(root, head) & changed
            other = sorted(f for f in changed if kind(f) == "application")
            orders = {f for f in changed if kind(f) == "orders"} | gone
            tests = sorted(f for f in changed - gone if kind(f) == "test")
            if orders and "reviewer" in last:  # a later reviewer is enough for these
                later = changed_since(root, last["reviewer"]["range"].rpartition("..")[2])
                orders &= later[0] | later[1] if later else orders  # all that it did not see
            where = "" if contained else (f"HEAD does not contain the approved commit {head}, and these files are not as "
                                          "approved (close the task on its branch, before the merge): ")
            if other:
                missing.append((where or f"changed after the last {final['role']} report, so it has to be reviewed "
                                "again: ") + ", ".join(other))
            if orders:
                missing.append((where or "changed after the last report, so a reviewer has to see it (orders to agents, "
                                "the deployment, a script, a deleted test): ") + ", ".join(sorted(orders)))
            if tests:
                notes.append("tests changed after the last report, not checked again: " + ", ".join(tests))
            if contained and git_out(root, "rev-list", "--merges", "--count", f"{head}..HEAD") != "0\n":
                notes.append("there are merges after the last report; what they brought was not looked at: "
                             + (", ".join(sorted(f for f in brought if kind(f) != "document")) or "only documents"))

    print(f"Closing check of {specs[0].name}, size {size or '?'}")
    for note in notes:
        print(f"NOTE    {note}")
    for item in missing:
        print(f"MISSING {item}")
    print("CANNOT BE CLOSED" if missing else "CAN BE CLOSED: the record is complete. It does not judge the reports.")
    return 1 if missing else 0


def by_hand(root: Path) -> tuple[bool | None, str]:
    """Run the check outside the hook, and remember the result."""
    key = tree_key(root)
    passed, out = run_check(root)
    if passed is None:
        return passed, out
    state = read_state(root)
    last_pass = state.get("last_pass")
    if passed:
        last_pass = pass_key(root, key)
    elif last_pass == key:  # the same tree fails now: its old pass no longer counts
        last_pass = None
    # A failure by hand keeps the count of blocks, or the limit would never be reached.
    write_state(root, {"last_pass": last_pass,
                       "last_fail": None if passed else state.get("last_fail"),
                       "blocks": 0 if passed else state.get("blocks", 0),
                       "result": "PASS" if passed else "FAIL"})
    return passed, out


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    root = project_root()
    if "--hook" in args:
        # The hook can start in any folder that the session went to, another repository included.
        root = project_root(Path(os.environ.get("CLAUDE_PROJECT_DIR") or "."))
        try:
            data = json.loads(sys.stdin.buffer.read().decode("utf-8", errors="replace"))
        except (OSError, AttributeError, ValueError, RecursionError):
            data = None
        data = data if isinstance(data, dict) else {}
        return hook(work_folder(root, data.get("cwd")), new_turn=data.get("stop_hook_active") is False)
    if hasattr(sys.stdout, "reconfigure"):  # a name the output cannot write must not hide the verdict
        sys.stdout.reconfigure(errors="backslashreplace")
    if "--close" in args:
        return close(root, (args[args.index("--close") + 1:] or [""])[0])
    passed, out = by_hand(root)
    print(out)
    notice = release_notice(root)
    print("CHECK NOT CONFIGURED" if passed is None else "CHECK PASS" if passed else "CHECK FAIL")
    if notice:
        print(notice)
    return 1 if passed is False else 0


if __name__ == "__main__":
    sys.exit(main())
