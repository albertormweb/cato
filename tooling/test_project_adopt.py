"""`update.sh <project> --adopt`, and the status fixes that came with it (spec 0003).

Same synthetic Cato and projects as test_project_status.py.
"""
import hashlib
import json
import os
import shutil
import subprocess

import pytest

import manifest
import project_status
from test_project_status import (  # noqa: F401 - cato and project are fixtures
    SECRET, _commit, _git, _link, _run, _snapshot, _status, cato, needs_modes, project)

MANIFEST = ".cato-manifest.json"

pytestmark = pytest.mark.skipif(shutil.which("bash") is None, reason="needs bash")


def _without_manifest(root):
    """The snapshot minus the manifest and the root's own mtime, which adding a file moves."""
    return {k: v for k, v in _snapshot(root).items() if k not in (".", MANIFEST)}


# --- adoption -----------------------------------------------------------------


def test_adoption_adds_only_the_manifest_and_repeating_it_changes_nothing(cato, project):
    (project / ".env").write_text(SECRET)
    (project / ".claude/commands").mkdir()
    (project / ".claude/commands/deploy.md").write_text(SECRET)
    (project / "memory/adr/0000-template.md").unlink()
    before = _without_manifest(project)
    out = _run(cato, project, "--adopt")
    assert out.returncode == 0, out.stderr
    assert _without_manifest(project) == before

    text = (project / MANIFEST).read_text(encoding="utf-8")
    data = json.loads(text)
    assert data["version"] == (cato / ".framework-version").read_text().strip()
    assert data["reference"] == _git(cato, "rev-parse", "HEAD")
    assert data["framework"] == {
        p: hashlib.sha256((cato / p).read_bytes()).hexdigest() for p in project_status.FRAMEWORK}
    assert data["shared"] == sorted(project_status.SHARED)
    assert data["template"] == {"memory/adr/0000-template.md": "absent"}
    assert "deploy" not in text and "check.json" not in text and SECRET not in text
    assert str(project) not in text and str(cato) not in text

    adopted = _snapshot(project)
    (cato / "new.txt").write_text("x")
    _commit(cato, "Cato moves on")
    again = _run(cato, project, "--adopt")
    assert again.returncode == 0 and _snapshot(project) == adopted

    code, _, rows = _status(cato, project)
    assert code == 0 and rows[MANIFEST][:2] == ("matching", "metadata")


def test_manifest_does_not_depend_on_line_endings(cato, project):
    for path in project_status.FRAMEWORK:
        if not path.endswith(".sh"):
            f = project / path
            f.write_bytes(f.read_bytes().replace(b"\n", b"\r\n"))
    assert _run(cato, project, "--adopt").returncode == 0
    data = json.loads((project / MANIFEST).read_text(encoding="utf-8"))
    assert data["framework"][".claude/flow.md"] == hashlib.sha256(
        (cato / ".claude/flow.md").read_bytes()).hexdigest()


@pytest.mark.parametrize("damage, code", [
    (lambda p: (p / ".claude/agents/reviewer.md").write_text("mine\n"), 1),
    (lambda p: (p / "tooling/check.py").unlink(), 1),
    (lambda p: (p / "CLAUDE.md").write_text("no imports\n"), 1),
    (lambda p: (p / ".framework-version").write_text("99.1\n"), 3),
    (lambda p: (p / ".framework-version").unlink(), 3),
])
def test_only_verified_projects_with_nothing_to_decide_are_adopted(cato, project, damage, code):
    damage(project)
    before = _snapshot(project)
    out = _run(cato, project, "--adopt")
    assert out.returncode == code and "not adopted" in out.stderr.lower()
    assert _snapshot(project) == before


@pytest.mark.parametrize("content", ["not json", "[]", "{}", '{"version": "0.7"}'])
def test_a_different_manifest_is_never_overwritten(cato, project, content):
    (project / MANIFEST).write_text(content)
    before = _snapshot(project)
    out = _run(cato, project, "--adopt")
    assert out.returncode == 1 and "manifest" in out.stderr
    assert _snapshot(project) == before
    code, _, rows = _status(cato, project)
    assert code == 1 and rows[MANIFEST][:2] == ("uncertain", "metadata")


def test_a_linked_manifest_is_not_written_through(cato, project, tmp_path):
    outside = tmp_path / "outside.json"
    _link(project / MANIFEST, outside)  # dangling: writing through it would create the file
    out = _run(cato, project, "--adopt")
    assert out.returncode == 1 and "manifest" in out.stderr and not outside.exists()


def test_after_adoption_a_change_is_seen_and_the_manifest_stands(cato, project):
    assert _run(cato, project, "--adopt").returncode == 0
    (project / ".claude/flow.md").write_text("mine\n")
    code, _, rows = _status(cato, project)
    assert code == 1 and rows[".claude/flow.md"][0] == "customised"
    assert rows[MANIFEST][0] == "matching"


def test_manifest_left_behind_by_an_upgrade_by_hand(cato, project):
    assert _run(cato, project, "--adopt").returncode == 0
    (cato / ".framework-version").write_text("0.8\n")
    (cato / ".claude/flow.md").write_text("new flow\n")
    _commit(cato, "0.8")
    for path in (".framework-version", ".claude/flow.md"):
        shutil.copy2(cato / path, project / path)
    code, text, rows = _status(cato, project)
    assert code == 1 and "Provenance: verified" in text
    assert rows[MANIFEST][0] == "uncertain"


@needs_modes
def test_project_that_cannot_be_written(cato, project):
    project.chmod(0o555)
    try:
        out = _run(cato, project, "--adopt")
    finally:
        project.chmod(0o755)
    assert out.returncode == 4 and "could not" in out.stderr
    assert not (project / MANIFEST).exists()


def test_one_action_at_a_time(cato, project):
    assert _run(cato, project, "--adopt").returncode == 0
    (project / MANIFEST).unlink()
    out = _run(cato, project, "--status", "--adopt")
    assert out.returncode == 2 and not (project / MANIFEST).exists()


# --- status fixes: the seven low findings of spec 0002 --------------------------


def test_claude_md_without_the_imports_needs_a_decision(cato, project):
    claude = project / "CLAUDE.md"
    claude.write_text(claude.read_text(encoding="utf-8").replace("@.claude/flow.md\n", ""),
                      encoding="utf-8")
    code, _, rows = _status(cato, project)
    assert code == 1 and "missing imports: @.claude/flow.md" in rows["CLAUDE.md"][2]


@pytest.mark.parametrize("name, line", [(".gitattributes", "*.sh text eol=lf"),
                                        (".gitignore", ".claude/.check-state.json")])
def test_lost_git_lines_need_a_decision(cato, project, name, line):
    path = project / name
    path.write_text(path.read_text().replace(line + "\n", "") + "own line\n")
    code, _, rows = _status(cato, project)
    assert code == 1 and rows[name][0] == "shared" and line in rows[name][2]


def test_git_lines_are_the_ones_setup_adds(cato, tmp_path):
    target = tmp_path / "bare"
    subprocess.run(["bash", str(cato / "setup.sh"), str(target), "--name", "n", "--stack", "s",
                    "--check", ""], check=True, capture_output=True)
    for name, lines in project_status.GIT_LINES.items():
        assert (target / name).read_text().splitlines() == list(lines)


def test_update_sh_through_a_link(cato, project, tmp_path):
    (tmp_path / "bin").mkdir()
    _link(tmp_path / "bin/first", cato / "update.sh")
    os.symlink("first", tmp_path / "bin/second")  # relative, and a link to a link
    out = subprocess.run(["bash", str(tmp_path / "bin/second"), str(project), "--status"],
                         capture_output=True, text=True)
    assert out.returncode == 0 and "Provenance: verified" in out.stdout


@needs_modes
def test_unread_files_are_not_counted_as_different(cato, project):
    flow = project / ".claude/flow.md"
    flow.chmod(0)
    (project / "tooling/check.py").write_text("mine\n")
    code, text, _ = _status(cato, project)
    flow.chmod(0o644)
    assert code == 4
    assert "1 framework file(s) do not match the reference, 1 not compared" in text


def test_absent_without_a_reference_is_explained(cato, project):
    (project / ".framework-version").write_text("0.3.1\n")
    (project / "tooling/check.py").unlink()
    code, _, rows = _status(cato, project)
    assert code == 3 and "may never have had it" in rows["tooling/check.py"][2]


def test_file_renamed_only_in_case_is_absent(cato, project):
    (project / ".claude/flow.md").rename(project / ".claude/FLOW.md")
    code, _, rows = _status(cato, project)
    assert code == 1 and rows[".claude/flow.md"][0] == "absent"
    assert rows[".claude/FLOW.md"][0] == "additional"


@needs_modes
def test_local_settings_stay_closed_even_if_cato_once_had_that_path(cato, project):
    for repo in (cato, project):
        (repo / ".claude/settings.local.json").write_text("{}\n")
    _commit(cato, "a slip")
    (cato / ".claude/settings.local.json").unlink()
    _commit(cato, "undone")
    (project / ".claude/settings.local.json").chmod(0)  # opening it would be exit 4
    code, _, rows = _status(cato, project)
    assert code == 0 and "not opened" in rows[".claude/settings.local.json"][2]


# --- found in review ----------------------------------------------------------


@pytest.mark.parametrize("path, code", [
    (".claude/config.md", 0),  # tuning values is legitimate
    ("memory/adr/0000-template.md", 0),  # so is deleting it
    (".claude/flow.md", 1),  # a real difference, not a lost origin
])
def test_the_manifest_fixes_the_reference(cato, project, path, code):
    """Two contents under one version: editing the project must not move its base."""
    with (cato / path).open("a") as fh:
        fh.write("\nsecond content\n")
    base = _commit(cato, "same version, other content")
    shutil.rmtree(project)
    subprocess.run(["bash", str(cato / "setup.sh"), str(project), "--name", "n", "--stack", "s",
                    "--check", ""], check=True, capture_output=True)
    assert _run(cato, project, "--adopt").returncode == 0
    assert json.loads((project / MANIFEST).read_text())["reference"] == base
    if path.startswith("memory"):
        (project / path).unlink()
    else:
        (project / path).write_text("neither content\n")
    got, text, rows = _status(cato, project)
    assert got == code and f"Reference: Cato {base[:12]}" in text
    assert rows[MANIFEST][0] == "matching"
    again = _snapshot(project)
    assert _run(cato, project, "--adopt").returncode == code and _snapshot(project) == again


@pytest.mark.parametrize("reference", ["0" * 40, "HEAD", None, 7])
def test_manifest_with_an_invented_commit_does_not_fit(cato, project, reference):
    assert _run(cato, project, "--adopt").returncode == 0
    data = json.loads((project / MANIFEST).read_text())
    data["reference"] = reference
    (project / MANIFEST).write_text(json.dumps(data))
    code, text, rows = _status(cato, project)
    assert code == 1 and "Provenance: verified" in text and rows[MANIFEST][0] == "uncertain"


def test_manifest_that_names_an_equal_commit_fits(cato, project):
    assert _run(cato, project, "--adopt").returncode == 0
    (cato / "other.txt").write_text("x")
    later = _commit(cato, "same installed files")
    data = json.loads((project / MANIFEST).read_text())
    data["reference"] = later
    (project / MANIFEST).write_text(json.dumps(data))
    code, text, rows = _status(cato, project)
    assert code == 0 and later[:12] in text and rows[MANIFEST][0] == "matching"


def test_creating_a_manifest_never_replaces_a_file(tmp_path):
    (tmp_path / MANIFEST).write_text("mine")
    with pytest.raises(FileExistsError):
        manifest.create(tmp_path, {})
    assert (tmp_path / MANIFEST).read_text() == "mine"


def test_another_clone_of_cato_is_not_a_project(cato, tmp_path):
    clone = tmp_path / "clone"
    _git(tmp_path, "clone", "-q", str(cato), str(clone))
    out = _run(cato, clone, "--adopt")
    assert out.returncode == 2 and "Cato repository" in out.stderr
    assert not (clone / MANIFEST).exists()
