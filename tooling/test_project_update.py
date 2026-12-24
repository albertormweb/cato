"""`update.sh <project> --update`, run as a user would (spec 0007).

Same synthetic Cato and projects as test_project_status.py. Nothing here is evidence about
a real project.
"""
import json
import os
import shutil

import pytest

from test_project_status import (  # noqa: F401 - cato and project are fixtures
    SECRET, _commit, _git, _link, _run, _snapshot, _status, cato, needs_modes, project)

MANIFEST = ".cato-manifest.json"
CHECK, FLOW, CONFIG = "tooling/check.py", ".claude/flow.md", ".claude/config.md"
REMOVED, ADDED = ".claude/minimalism-ladder.md", ".claude/agents/helper.md"

pytestmark = pytest.mark.skipif(shutil.which("bash") is None, reason="needs bash")


def _release(cato, version, changes):
    """A new Cato version. `changes`: path -> text to append, or None to remove the file."""
    for path, text in changes.items():
        target = cato / path
        if text is None:
            target.unlink()
            continue
        old = target.read_text(encoding="utf-8") if target.exists() else ""
        target.write_text(old + text, encoding="utf-8")
    (cato / ".framework-version").write_text(version + "\n")
    return _commit(cato, f"release {version}")


def _contents(root):
    """path -> bytes of every file outside .git."""
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*"))
            if p.is_file() and ".git" not in p.relative_to(root).parts}


def _changed(before, after):
    return {p for p in before.keys() | after.keys() if before.get(p) != after.get(p)}


@pytest.fixture
def adopted(cato, project):
    """Installed, adopted and committed: the starting point of every update."""
    (project / "src.py").write_text("print('the project')\n")
    assert _run(cato, project, "--adopt").returncode == 0
    _commit(project, "adopt")
    return project


# --- preview --------------------------------------------------------------------


def test_the_default_is_a_preview_that_writes_nothing(cato, adopted):
    old = json.loads((adopted / MANIFEST).read_text())["version"]
    new = _release(cato, "9.0", {CHECK: "# new\n", ADDED: "new\n", REMOVED: None})
    (adopted / ".env").write_text(SECRET)
    before = _snapshot(adopted)
    out = _run(cato, adopted, "--update")
    assert out.returncode == 0, out.stderr
    assert _snapshot(adopted) == before
    for text in (old, "9.0", new, CHECK, ADDED, REMOVED, "--apply"):
        assert text in out.stdout
    assert FLOW not in out.stdout and SECRET not in out.stdout


def test_applying_needs_the_revision_that_was_previewed(cato, adopted):
    _release(cato, "9.0", {CHECK: "# new\n"})
    before = _snapshot(adopted)
    out = _run(cato, adopted, "--update", "--apply")
    assert out.returncode == 2 and "--to" in out.stderr
    assert _snapshot(adopted) == before


# --- apply ----------------------------------------------------------------------


def test_apply_changes_only_what_cato_changed_and_commits_nothing(cato, adopted):
    os.chmod(adopted / CHECK, 0o755)
    _commit(adopted, "mode")
    new = _release(cato, "9.0", {CHECK: "# new\n", CONFIG: "\nnew section\n", ADDED: "new\n",
                                 REMOVED: None})
    (cato / CHECK).write_text("uncommitted edit in Cato\n")
    before, head = _contents(adopted), _git(adopted, "rev-parse", "HEAD")
    out = _run(cato, adopted, "--update", "--to", new, "--apply")
    assert out.returncode == 0, out.stderr

    after = _contents(adopted)
    assert _changed(before, after) == {CHECK, CONFIG, ADDED, REMOVED, MANIFEST,
                                       ".framework-version"}
    for path in (CHECK, CONFIG, ADDED):
        assert after[path].decode() == _git(cato, "show", f"{new}:{path}") + "\n"
    assert REMOVED not in after
    if os.name != "nt":
        assert os.stat(adopted / CHECK).st_mode & 0o777 == 0o755
    data = json.loads(after[MANIFEST])
    assert (data["version"], data["reference"]) == ("9.0", new)
    assert _git(adopted, "rev-parse", "HEAD") == head
    assert _git(adopted, "diff", "--cached", "--name-only") == ""

    code, _, rows = _status(cato, adopted)
    assert code == 0 and rows[MANIFEST][0] == "matching"


def test_applying_again_changes_nothing(cato, adopted):
    new = _release(cato, "9.0", {CHECK: "# new\n"})
    assert _run(cato, adopted, "--update", "--to", new, "--apply").returncode == 0
    before = _snapshot(adopted)
    for args in ((), ("--to", new, "--apply")):
        out = _run(cato, adopted, "--update", *args)
        assert out.returncode == 0 and "up to date" in out.stdout.lower()
        assert _snapshot(adopted) == before


def test_a_version_number_names_the_target_if_it_has_one_content(cato, adopted):
    first = _release(cato, "9.0", {CHECK: "# one\n"})
    (cato / "README.md").write_text("not installed in projects\n")
    _commit(cato, "docs")
    out = _run(cato, adopted, "--update", "--to", "9.0")
    assert out.returncode == 0 and first in out.stdout
    _release(cato, "9.0", {CHECK: "# two\n"})
    out = _run(cato, adopted, "--update", "--to", "9.0")
    assert out.returncode == 2 and "9.0" in out.stderr and "commit" in out.stderr


# --- the project's own changes --------------------------------------------------


def test_a_customised_file_that_cato_did_not_change_is_kept(cato, adopted):
    (adopted / FLOW).write_text("mine\n")
    _commit(adopted, "customise")
    new = _release(cato, "9.0", {CHECK: "# new\n"})
    out = _run(cato, adopted, "--update", "--to", new, "--apply")
    assert out.returncode == 0, out.stderr
    assert FLOW in out.stdout and (adopted / FLOW).read_text() == "mine\n"
    assert (adopted / CHECK).read_text(encoding="utf-8").endswith("# new\n")


@pytest.mark.parametrize("path", [FLOW, CONFIG, ADDED, REMOVED])
def test_a_file_changed_on_both_sides_stops_the_whole_update(cato, adopted, path):
    (adopted / path).write_text("mine\n")
    _commit(adopted, "customise")
    new = _release(cato, "9.0", {CHECK: "# new\n", FLOW: "new\n", CONFIG: "new\n",
                                 ADDED: "new\n", REMOVED: None})
    before = _snapshot(adopted)
    for args in ((), ("--to", new, "--apply")):
        out = _run(cato, adopted, "--update", *args)
        assert out.returncode == 1 and path in out.stdout + out.stderr
        assert _snapshot(adopted) == before
    # The human settled that file and says so.
    out = _run(cato, adopted, "--update", "--to", new, "--keep", path, "--apply")
    assert out.returncode == 0, out.stderr
    assert (adopted / path).read_text() == "mine\n"
    assert (adopted / CHECK).read_text(encoding="utf-8").endswith("# new\n")


def test_a_file_the_project_deleted_is_not_brought_back_silently(cato, adopted):
    (adopted / FLOW).unlink()
    _commit(adopted, "delete")
    new = _release(cato, "9.0", {FLOW: "new\n"})
    out = _run(cato, adopted, "--update", "--to", new, "--apply")
    assert out.returncode == 1 and FLOW in out.stdout + out.stderr
    assert not (adopted / FLOW).exists()


def test_claude_md_is_never_edited_but_its_change_is_announced(cato, adopted):
    new = _release(cato, "9.0", {"CLAUDE.md": "\n@.claude/more.md\n", ".claude/more.md": "x\n"})
    before = _contents(adopted)
    out = _run(cato, adopted, "--update", "--to", new, "--apply")
    assert out.returncode == 0 and "CLAUDE.md" in out.stdout
    assert _changed(before, _contents(adopted)) == {".claude/more.md", MANIFEST,
                                                    ".framework-version"}
    code, _, rows = _status(cato, adopted)
    assert code == 1 and "missing imports" in rows["CLAUDE.md"][2]


def test_a_link_is_never_written_through(cato, adopted, tmp_path):
    outside = tmp_path / "outside.md"
    outside.write_bytes((adopted / FLOW).read_bytes())
    (adopted / FLOW).unlink()
    _link(adopted / FLOW, outside)
    _commit(adopted, "link")
    new, before = _release(cato, "9.0", {FLOW: "new\n"}), outside.read_bytes()
    out = _run(cato, adopted, "--update", "--to", new, "--apply")
    assert out.returncode == 1 and FLOW in out.stdout + out.stderr
    assert outside.read_bytes() == before and (adopted / FLOW).is_symlink()


# --- recovery -------------------------------------------------------------------


def test_what_git_could_not_bring_back_is_not_overwritten(cato, project):
    assert _run(cato, project, "--adopt").returncode == 0  # nothing committed
    new = _release(cato, "9.0", {CHECK: "# new\n"})
    before = _contents(project)
    out = _run(cato, project, "--update", "--to", new, "--apply")
    assert out.returncode == 1 and "commit" in out.stderr.lower()
    assert _contents(project) == before


def test_uncommitted_work_elsewhere_does_not_matter_and_survives(cato, adopted):
    new = _release(cato, "9.0", {CHECK: "# new\n"})
    (adopted / "src.py").write_text("half done\n")
    assert _run(cato, adopted, "--update", "--to", new, "--apply").returncode == 0
    assert (adopted / "src.py").read_text() == "half done\n"


@needs_modes
def test_a_failure_halfway_leaves_the_project_as_it_was(cato, adopted):
    new = _release(cato, "9.0", {FLOW: "new\n", ADDED: "new\n", REMOVED: None, CHECK: "# new\n"})
    before = _contents(adopted)
    (adopted / "tooling").chmod(0o555)
    try:
        out = _run(cato, adopted, "--update", "--to", new, "--apply")
    finally:
        (adopted / "tooling").chmod(0o755)
    assert out.returncode == 4 and CHECK in out.stderr
    assert _contents(adopted) == before


@pytest.mark.parametrize("done", [[FLOW], [FLOW, CHECK, ".framework-version"]])
def test_an_interrupted_update_is_finished_by_running_it_again(cato, adopted, done):
    new = _release(cato, "9.0", {FLOW: "new\n", CHECK: "# new\n"})
    for path in done:  # what a power cut would leave
        shutil.copyfile(cato / path, adopted / path)
    out = _run(cato, adopted, "--update", "--to", new, "--apply")
    assert out.returncode == 0, out.stderr
    assert _status(cato, adopted)[0] == 0
    # And Git undoes it all.
    _git(adopted, "checkout", "--", ".")
    assert _git(adopted, "status", "--porcelain") == ""


# --- what is refused ------------------------------------------------------------


@pytest.mark.parametrize("damage", ["no manifest", "another commit", "not json"])
def test_without_a_verified_base_there_is_no_update(cato, adopted, damage):
    path = adopted / MANIFEST
    if damage == "no manifest":
        path.unlink()
    elif damage == "not json":
        path.write_text("{")
    else:
        path.write_text(json.dumps({**json.loads(path.read_text()), "reference": "0" * 40}))
    _commit(adopted, "damage")
    new = _release(cato, "9.0", {CHECK: "# new\n"})
    before = _snapshot(adopted)
    out = _run(cato, adopted, "--update", "--to", new, "--apply")
    assert out.returncode == 3 and "--adopt" in out.stderr
    assert _snapshot(adopted) == before


def test_an_older_or_unknown_target_is_refused(cato, adopted):
    base = _git(cato, "rev-parse", "HEAD")
    new = _release(cato, "9.0", {CHECK: "# new\n"})
    assert _run(cato, adopted, "--update", "--to", new, "--apply").returncode == 0
    before = _snapshot(adopted)
    for target, word in ((base, "older"), ("f" * 40, "f" * 40), ("8.8", "8.8")):
        out = _run(cato, adopted, "--update", "--to", target, "--apply")
        assert out.returncode == 2 and word in out.stderr
        assert _snapshot(adopted) == before


# --- edges ----------------------------------------------------------------------


def test_keep_also_holds_for_a_file_the_project_did_not_change(cato, adopted):
    new = _release(cato, "9.0", {FLOW: "new\n", CHECK: "# new\n"})
    before = (adopted / FLOW).read_bytes()
    out = _run(cato, adopted, "--update", "--to", new, "--keep", FLOW, "--apply")
    assert out.returncode == 0 and (adopted / FLOW).read_bytes() == before


def test_an_absent_optional_template_stays_absent(cato, adopted):
    template = "memory/adr/0000-template.md"
    (adopted / template).unlink()
    _commit(adopted, "no template")
    new = _release(cato, "9.0", {template: "new\n", CHECK: "# new\n"})
    out = _run(cato, adopted, "--update", "--to", new, "--apply")
    assert out.returncode == 0 and not (adopted / template).exists()
    assert "absent" in next(l for l in out.stdout.splitlines() if template in l)
    assert json.loads((adopted / MANIFEST).read_text())["template"] == {template: "absent"}
    assert _status(cato, adopted)[0] == 0


def test_a_file_with_the_same_name_in_other_capitals_survives(cato, adopted):
    other = adopted / ".claude/agents/Helper.md"
    other.write_text("mine\n")
    _commit(adopted, "helper")
    new = _release(cato, "9.0", {ADDED: "new\n"})
    out = _run(cato, adopted, "--update", "--to", new, "--apply")
    # On a disk that ignores case it is the same file: stop. Elsewhere there is room for both.
    assert out.returncode in (0, 1) and other.read_text() == "mine\n"


@needs_modes
def test_a_failure_removes_the_folders_it_created(cato, adopted):
    (cato / ".claude/skills/extra").mkdir()
    new = _release(cato, "9.0", {".claude/skills/extra/SKILL.md": "new\n", CHECK: "# new\n"})
    before = {p for p in adopted.rglob("*") if ".git" not in p.relative_to(adopted).parts}
    (adopted / "tooling").chmod(0o555)
    try:
        assert _run(cato, adopted, "--update", "--to", new, "--apply").returncode == 4
    finally:
        (adopted / "tooling").chmod(0o755)
    assert before == {p for p in adopted.rglob("*") if ".git" not in p.relative_to(adopted).parts}


def test_the_rest_of_an_interrupted_write_is_cleaned(cato, adopted):
    new = _release(cato, "9.0", {CHECK: "# new\n"})
    (adopted / (CHECK + ".cato-tmp")).write_text("half")
    assert _run(cato, adopted, "--update", "--to", new, "--apply").returncode == 0
    assert not (adopted / (CHECK + ".cato-tmp")).exists()


@pytest.mark.parametrize("args", [["--status", "--to", "9.0"], ["--adopt", "--keep", FLOW],
                                  ["--update", "--keep", "src.py"], ["--update", "--keep", "CLAUDE.md"],
                                  ["--update", "--to", "HEAD"], ["--update", "--status"]])
def test_wrong_use_is_refused(cato, adopted, args):
    _release(cato, "9.0", {CHECK: "# new\n"})
    before = _snapshot(adopted)
    assert _run(cato, adopted, *args).returncode == 2
    assert _snapshot(adopted) == before
