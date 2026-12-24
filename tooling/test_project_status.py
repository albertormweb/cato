"""`update.sh <project> --status`, run as a user would (spec 0002).

A synthetic Cato repository, built from this working tree, installs synthetic projects
with the real `setup.sh`. Nothing here is evidence about a real project.
"""
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

import project_status

ROOT = Path(__file__).resolve().parents[1]
SHIPPED = (".claude", "CLAUDE.md", ".framework-version", "setup.sh", "update.sh",
           "specs/TEMPLATE.md", "memory/adr/0000-template.md", "tooling")
SECRET = "do-not-print-me"

pytestmark = pytest.mark.skipif(shutil.which("bash") is None, reason="needs bash")
needs_modes = pytest.mark.skipif(os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0),
                                 reason="needs enforced file permissions")


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                           "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", *args],
                          cwd=repo, check=True, capture_output=True, text=True).stdout.strip()


def _commit(cato: Path, message: str) -> str:
    _git(cato, "add", "-A", "-f")
    _git(cato, "commit", "-q", "-m", message)
    return _git(cato, "rev-parse", "HEAD")


def _install(cato: Path, target: Path) -> Path:
    subprocess.run(["bash", str(cato / "setup.sh"), str(target), "--name", "Sample",
                    "--stack", "Python", "--check", "python -m pytest -q"],
                   check=True, capture_output=True)
    return target


@pytest.fixture
def cato(tmp_path):
    repo = tmp_path / "cato repo"
    repo.mkdir()
    ignore = shutil.ignore_patterns("settings.local.json", ".check-state.json", "__pycache__",
                                    ".pytest_cache", "test_*", ".DS_Store")
    for rel in SHIPPED:
        src, dst = ROOT / rel, repo / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, dst, ignore=ignore)
        elif src.exists():
            shutil.copy2(src, dst)
    _git(repo, "init", "-q")
    _commit(repo, "ship")
    return repo


@pytest.fixture
def project(cato, tmp_path):
    return _install(cato, tmp_path / "my project")


def _run(cato: Path, *args) -> subprocess.CompletedProcess:
    return subprocess.run(["bash", str(cato / "update.sh"), *map(str, args)],
                          capture_output=True, text=True)


def _status(cato: Path, project: Path):
    out = _run(cato, project, "--status")
    return out.returncode, out.stdout, _rows(out.stdout)


def _rows(text: str) -> dict:
    """path -> (status, owner, note), from the table under the STATUS header."""
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("STATUS"))
    rows = {}
    for line in lines[start + 1:]:
        if not line.strip():
            break
        status, owner, path, *note = re.split(r"\s{2,}", line.strip())
        assert path not in rows, f"{path} reported twice"
        rows[path] = (status, owner, " ".join(note))
    return rows


def _snapshot(root: Path) -> dict:
    """Everything under root, .git and ignored files included: type, mode, mtime, content."""
    snap = {}
    for p in [root, *sorted(root.rglob("*"))]:
        st = p.lstat()
        body = os.readlink(p) if p.is_symlink() else p.read_bytes() if p.is_file() else None
        snap[str(p.relative_to(root))] = (st.st_mode, st.st_mtime_ns, body)
    return snap


def _link(path: Path, target: Path) -> None:
    try:
        path.symlink_to(target, target_is_directory=target.is_dir())
    except OSError:
        pytest.skip("cannot create symbolic links here")


def test_clean_install_is_verified_and_every_installed_path_is_classified(cato, project):
    code, text, rows = _status(cato, project)
    assert code == 0
    assert "Declared version: " + (ROOT / ".framework-version").read_text().strip() in text
    assert _git(cato, "rev-parse", "--short=12", "HEAD") in text
    assert "Provenance: verified" in text
    installed = {p.relative_to(project).as_posix() for p in project.rglob("*")
                 if p.is_file() and ".git" not in p.relative_to(project).parts}
    assert set(rows) == installed  # setup.sh and the inventory have not drifted apart
    assert rows["tooling/human_ledger.py"][:2] == ("matching", "framework")
    assert rows["memory/human-ledger.jsonl"][1] == "project"
    assert rows["CLAUDE.md"][:2] == ("shared", "shared")
    assert not {r[0] for r in rows.values()} & {"absent", "additional", "uncertain"}


def test_modified_reviewer_shows_although_the_version_is_the_same(cato, project):
    reviewer = project / ".claude/agents/reviewer.md"
    reviewer.write_text(reviewer.read_text(encoding="utf-8") + SECRET, encoding="utf-8")
    code, text, rows = _status(cato, project)
    assert code == 1
    assert rows[".claude/agents/reviewer.md"][:2] == ("customised", "framework")
    assert rows[".claude/agents/auditor.md"][0] == "matching"
    assert "Provenance: partial" in text and SECRET not in text


def test_missing_framework_file_needs_a_decision(cato, project):
    (project / "tooling/check.py").unlink()
    code, _, rows = _status(cato, project)
    assert code == 1 and rows["tooling/check.py"][:2] == ("absent", "framework")


def test_legitimate_customisation_is_not_a_conflict(cato, project):
    (project / ".claude/commands").mkdir()
    (project / ".claude/commands/deploy.md").write_text(SECRET)
    (project / ".claude/check-known-failures.txt").write_text(SECRET)
    (project / ".claude/check.json").write_text('{"command": ["make", "%s"]}' % SECRET)
    (project / "memory/adr/0000-template.md").unlink()
    with (project / ".claude/config.md").open("a") as fh:
        fh.write("\n- payments\n")
    code, text, rows = _status(cato, project)
    assert code == 0 and "Provenance: verified" in text
    assert rows[".claude/commands/deploy.md"][0] == "additional"
    assert rows[".claude/check-known-failures.txt"][0] == "additional"
    assert rows[".claude/check.json"][:2] == ("customised", "project")
    assert rows["memory/adr/0000-template.md"][:2] == ("absent", "template")
    assert rows[".claude/config.md"][:2] == ("shared", "shared")
    assert SECRET not in text


def test_file_from_an_older_cato_is_named_as_such(cato, project):
    version = cato / ".framework-version"
    current = version.read_text()
    version.write_text("0.3.1\n")
    old = cato / ".claude/commands/post-audit.md"
    old.parent.mkdir()
    old.write_text("old command\n")
    shipped_in = _commit(cato, "old command")
    old.unlink()
    version.write_text(current)
    _commit(cato, "remove it")
    (project / ".claude/commands").mkdir()
    (project / ".claude/commands/post-audit.md").write_text("old command\n")
    code, _, rows = _status(cato, project)
    status, _, note = rows[".claude/commands/post-audit.md"]
    assert code == 0 and status == "uncertain" and shipped_in[:12] in note


@pytest.mark.parametrize("version", [None, "", "99.1", "0.3.1", "not a version"])
def test_origin_that_cannot_be_checked_is_unverified(cato, project, version):
    shipped = (cato / ".framework-version").read_text()
    (cato / ".framework-version").write_text("0.3.1\n")
    _commit(cato, "a commit that declares an old version")
    (cato / ".framework-version").write_text(shipped)
    _commit(cato, "current again")
    path = project / ".framework-version"
    path.unlink() if version is None else path.write_text(version + "\n")
    before = _snapshot(project)
    code, text, rows = _status(cato, project)
    assert code == 3 and "Provenance: unverified" in text
    assert rows[".claude/flow.md"][0] == "uncertain"
    assert _snapshot(project) == before


def test_one_version_with_two_contents_picks_the_one_that_fits(cato, project):
    first = _git(cato, "rev-parse", "--short=12", "HEAD")
    flow = cato / ".claude/flow.md"
    flow.write_text(flow.read_text(encoding="utf-8") + "\nmore\n", encoding="utf-8")
    second = _commit(cato, "same version, other content")[:12]
    code, text, rows = _status(cato, project)
    assert code == 0 and first in text and second not in text
    assert rows[".claude/flow.md"][0] == "matching"


def test_uncommitted_edits_in_cato_are_not_the_reference(cato, project):
    (cato / ".claude/flow.md").write_text("draft\n")
    code, _, rows = _status(cato, project)
    assert code == 0 and rows[".claude/flow.md"][0] == "matching"


def test_same_report_twice_and_target_untouched(cato, project):
    (project / ".env").write_text(SECRET)
    (project / "_review").mkdir()
    (project / "_review/ignored.txt").write_text(SECRET)
    (project / "untracked.txt").write_text(SECRET)
    nested = project / ".worktrees/other/.claude"
    nested.mkdir(parents=True)
    (nested / "flow.md").write_text(SECRET)
    before = _snapshot(project)
    first, second = _run(cato, project, "--status"), _run(cato, project, "--status")
    assert first.returncode == 0 and "Provenance: verified" in first.stdout
    assert first.stdout == second.stdout
    assert _snapshot(project) == before
    assert SECRET not in first.stdout and str(project) not in first.stdout
    assert ".worktrees" not in first.stdout and ".env" not in first.stdout


@needs_modes
def test_read_only_target(cato, project):
    paths = [project, *project.rglob("*")]
    modes = {p: p.stat().st_mode for p in paths}
    for p in paths:
        p.chmod(0o555 if p.is_dir() else 0o444)
    try:
        code, text, _ = _status(cato, project)
    finally:
        for p, mode in modes.items():
            p.chmod(mode)
    assert code == 0 and "Provenance: verified" in text


@needs_modes
def test_unreadable_file_is_a_read_error_not_a_difference(cato, project):
    flow = project / ".claude/flow.md"
    flow.chmod(0)
    code, _, rows = _status(cato, project)
    flow.chmod(0o644)
    assert code == 4
    assert rows[".claude/flow.md"][0] == "uncertain" and "read" in rows[".claude/flow.md"][2]


@needs_modes
def test_private_files_are_never_opened(cato, project):
    (project / ".claude/settings.local.json").write_text(SECRET)
    (project / ".env").write_text(SECRET)
    private = [project / rel for rel in
               (".claude/settings.local.json", ".env", "memory/human-ledger.jsonl")]
    for p in private:
        p.chmod(0)  # opening any of them would be a read error, exit 4
    code, text, _ = _status(cato, project)
    assert code == 0 and "Provenance: verified" in text


def test_line_endings_only(cato, project):
    flow = project / ".claude/flow.md"
    flow.write_bytes(flow.read_bytes().replace(b"\n", b"\r\n"))
    code, _, rows = _status(cato, project)
    assert code == 0 and rows[".claude/flow.md"][0] == "matching"
    assert "line endings" in rows[".claude/flow.md"][2]

    launcher = project / "tooling/py.sh"  # sh cannot run a CRLF script: the hooks break
    launcher.write_bytes(launcher.read_bytes().replace(b"\n", b"\r\n"))
    code, _, rows = _status(cato, project)
    assert code == 1 and rows["tooling/py.sh"][0] == "customised"
    assert "line endings" in rows["tooling/py.sh"][2]


@pytest.mark.parametrize("rel", [".claude/flow.md", ".claude/agents"])
def test_links_are_not_followed(cato, project, tmp_path, rel):
    outside = tmp_path / "outside"
    shutil.move(str(project / rel), str(outside))  # same content: following it would match
    if outside.is_dir():
        (outside / f"{SECRET}.md").write_text("x")
    _link(project / rel, outside)
    code, text, rows = _status(cato, project)
    path = rel if rel.endswith(".md") else rel + "/reviewer.md"
    assert code == 1 and rows[path][0] == "uncertain" and "link" in rows[path][2]
    assert SECRET not in text


def test_wrong_target_is_a_usage_error(cato, project, tmp_path):
    (tmp_path / "empty").mkdir()
    (tmp_path / "file").write_text("x")
    for target in (tmp_path / "nowhere", tmp_path / "empty", tmp_path / "file", cato):
        out = _run(cato, target, "--status")
        assert out.returncode == 2 and out.stderr.strip() and not out.stdout
    assert _run(cato, project, "--status").returncode == 0


@pytest.mark.parametrize("args", [[], ["--apply"], ["--all"], ["--rollback"],
                                  ["--status", "--apply"], ["--status", "second"]])
def test_unsupported_use_is_refused(cato, project, args):
    before = _snapshot(project)
    out = _run(cato, project, *args)
    assert out.returncode == 2 and "usage" in out.stderr.lower() and not out.stdout
    assert _snapshot(project) == before


# --- found in review ----------------------------------------------------------


def test_inventory_constant_is_what_setup_installs(cato, project):
    _, _, rows = _status(cato, project)
    assert {p for p, r in rows.items() if r[1] == "framework"} == set(project_status.FRAMEWORK)


def test_file_that_setup_left_out_is_not_missing(cato, project):
    """0.7 had post-audit.md in .claude/, and its setup.sh did not install it."""
    left_out = cato / ".claude/commands/post-audit.md"
    left_out.parent.mkdir()
    left_out.write_text("old command\n")
    _git(cato, "add", "-A", "-f")
    _git(cato, "commit", "-q", "--amend", "-m", "as in 0.7")
    code, text, rows = _status(cato, project)
    assert code == 0 and "Provenance: verified" in text
    assert ".claude/commands/post-audit.md" not in rows


def test_without_a_reference_cato_files_keep_their_owner(cato, project):
    (project / ".framework-version").write_text("99.1\n")
    (project / ".claude/agents/reviewer.md").unlink()
    code, text, rows = _status(cato, project)
    assert code == 3 and "does not install" not in text
    assert rows[".claude/flow.md"][:2] == ("uncertain", "framework")
    assert rows[".claude/agents/reviewer.md"][:2] == ("absent", "framework")


def test_two_contents_that_fit_equally_are_unverified(cato, project):
    (project / ".claude/flow.md").write_text("neither of the two\n")
    (cato / ".claude/flow.md").write_text("other\n")
    _commit(cato, "same version, other flow")
    code, text, _ = _status(cato, project)
    assert code == 3 and "fit equally well" in text


def test_cato_without_history_is_unverified(cato, project):
    shutil.move(str(cato / ".git"), str(cato / "no-git"))
    code, text, rows = _status(cato, project)
    assert code == 3 and "Provenance: unverified" in text
    assert rows[".claude/flow.md"][:2] == ("uncertain", "framework")


def test_shared_files_are_described(cato, project):
    with (project / ".claude/config.md").open("a") as fh:
        fh.write("\n- payments\n")
    claude = project / "CLAUDE.md"
    claude.write_text(claude.read_text(encoding="utf-8").replace("@.claude/flow.md\n", ""),
                      encoding="utf-8")
    _, _, rows = _status(cato, project)
    assert "differs" in rows[".claude/config.md"][2]
    assert "missing imports: @.claude/flow.md" in rows["CLAUDE.md"][2]
    claude.unlink()
    (project / "PLANNING.md").unlink()
    code, _, rows = _status(cato, project)
    assert code == 1 and rows["CLAUDE.md"][0] == "absent" and rows["PLANNING.md"][0] == "absent"


@needs_modes
def test_project_file_names_are_not_patterns(cato, project):
    old = cato / ".claude/commands/post-audit.md"
    old.parent.mkdir()
    old.write_text("old command\n")
    _commit(cato, "a path that the pattern below matches")
    own = project / ".claude/commands/post-*.md"
    own.parent.mkdir()
    own.write_text(SECRET)
    own.chmod(0)  # opening it would be a read error
    code, _, rows = _status(cato, project)
    assert code == 0 and rows[".claude/commands/post-*.md"][0] == "additional"


def test_file_where_a_directory_is_expected_is_listed(cato, project):
    (project / ".claude/commands").write_text("x")
    code, _, rows = _status(cato, project)
    assert code == 0 and rows[".claude/commands"][0] == "additional"
