"""`update.sh <project> --update`, run as a user would (spec 0007).

Same synthetic Cato and projects as test_project_status.py. Nothing here is evidence about
a real project.
"""
import json
import os
import shutil
import subprocess
import sys

import pytest

from test_project_status import (  # noqa: F401 - cato and project are fixtures
    SECRET, _commit, _git, _install, _link, _run, _snapshot, _status, cato, needs_modes, project)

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


AREAS = "- <none yet>"
OWN = "- Payments: anything that charges a card\n- Personal data of customers"
LIMIT, TUNED = "| `auditor` cycles on L | 2 |", "| `auditor` cycles on L | 3 |"


@pytest.fixture
def with_values(adopted):
    """The project filled in its critical areas and tuned a number, and committed it."""
    text = (adopted / CONFIG).read_text(encoding="utf-8")
    assert AREAS in text and LIMIT in text
    (adopted / CONFIG).write_text(text.replace(AREAS, OWN).replace(LIMIT, TUNED), encoding="utf-8")
    _commit(adopted, "our values")
    return adopted


def _merged(cato, new):
    text = _git(cato, "show", f"{new}:{CONFIG}") + "\n"
    return text.replace(AREAS, OWN).replace(LIMIT, TUNED)


def test_the_projects_values_and_catos_changes_are_merged(cato, with_values):
    new = _release(cato, "9.0", {CONFIG: "\n## New section\n\nnew rule\n"})
    before = _contents(with_values)
    out = _run(cato, with_values, "--update")
    assert out.returncode == 0, out.stderr
    assert ["merge", CONFIG] in [line.split()[:2] for line in out.stdout.splitlines()]
    assert _contents(with_values) == before
    out = _run(cato, with_values, "--update", "--to", new, "--apply")
    assert out.returncode == 0, out.stderr
    assert (with_values / CONFIG).read_text(encoding="utf-8") == _merged(cato, new)
    assert _changed(before, _contents(with_values)) == {CONFIG, MANIFEST, ".framework-version"}
    assert _status(cato, with_values)[0] == 0


@pytest.mark.parametrize("finished", [True, False])
def test_merging_again_changes_nothing(cato, with_values, finished):
    new = _release(cato, "9.0", {CONFIG: "\nnew rule\n"})
    if finished:
        assert _run(cato, with_values, "--update", "--to", new, "--apply").returncode == 0
    else:  # a power cut after the first file, before the version and the manifest
        (with_values / CONFIG).write_text(_merged(cato, new), encoding="utf-8")
    for _ in range(2):
        out = _run(cato, with_values, "--update", "--to", new, "--apply")
        assert out.returncode == 0, out.stderr
        assert (with_values / CONFIG).read_text(encoding="utf-8") == _merged(cato, new)
    assert "up to date" in out.stdout.lower()


def test_a_file_already_merged_by_hand_needs_no_keep(cato, with_values):
    new = _release(cato, "9.0", {CONFIG: "\nnew rule\n"})
    (with_values / CONFIG).write_text(_merged(cato, new), encoding="utf-8")
    _commit(with_values, "merged by hand")
    out = _run(cato, with_values, "--update", "--to", new, "--apply")
    assert out.returncode == 0, out.stderr
    assert (with_values / CONFIG).read_text(encoding="utf-8") == _merged(cato, new)


def test_a_merge_by_hand_that_was_left_half_done_is_completed(cato, with_values):
    text = (cato / CONFIG).read_text(encoding="utf-8")
    title = text.splitlines()[0]
    (cato / CONFIG).write_text(text.replace(title, "# Another title", 1), encoding="utf-8")
    new = _release(cato, "9.0", {CONFIG: "\nnew rule\n"})
    (with_values / CONFIG).write_text(_merged(cato, new).replace("# Another title", title, 1), encoding="utf-8")
    _commit(with_values, "merged by hand, except the title")
    out = _run(cato, with_values, "--update", "--to", new, "--apply")
    assert out.returncode == 0, out.stderr
    assert (with_values / CONFIG).read_text(encoding="utf-8") == _merged(cato, new)


def test_a_file_with_windows_line_endings_is_merged(cato, with_values):
    data = (with_values / CONFIG).read_bytes()
    (with_values / CONFIG).write_bytes(data.replace(b"\n", b"\r\n"))
    _git(with_values, "config", "core.autocrlf", "false")
    _commit(with_values, "windows")
    new = _release(cato, "9.0", {CONFIG: "\nnew rule\n"})
    out = _run(cato, with_values, "--update", "--to", new, "--apply")
    assert out.returncode == 0, out.stderr
    assert (with_values / CONFIG).read_bytes().replace(b"\r\n", b"\n").decode() == _merged(cato, new)


@pytest.mark.parametrize("how", ["fresh", "by hand", "interrupted"])
def test_text_inserted_next_to_the_projects_values_is_not_added_twice(cato, with_values, how):
    text = (cato / CONFIG).read_text(encoding="utf-8")
    assert AREAS + "\n\n## Severity" in text
    (cato / CONFIG).write_text(text.replace(
        AREAS + "\n\n## Severity", AREAS + "\n\n### Rules for areas\n\nnew text\n\n## Severity"), encoding="utf-8")
    new = _release(cato, "9.0", {CHECK: "# new\n"})
    if how != "fresh":
        (with_values / CONFIG).write_text(_merged(cato, new), encoding="utf-8")
    if how == "by hand":
        _commit(with_values, "merged by hand")
    out = _run(cato, with_values, "--update", "--to", new, "--apply")
    assert out.returncode == 0, out.stderr
    assert (with_values / CONFIG).read_text(encoding="utf-8") == _merged(cato, new)


def test_catos_text_placed_elsewhere_by_the_human_stops_instead_of_repeating(cato, with_values):
    new = _release(cato, "9.0", {CONFIG: "\n## New section\n\nnew rule\n"})
    text = (with_values / CONFIG).read_text(encoding="utf-8")
    (with_values / CONFIG).write_text(text.replace("## Severity", "## New section\n\nnew rule\n\n## Severity", 1),
                                      encoding="utf-8")
    _commit(with_values, "merged by hand, in another place")
    before = _snapshot(with_values)
    out = _run(cato, with_values, "--update", "--to", new, "--apply")
    assert out.returncode == 1 and CONFIG in out.stderr
    assert _snapshot(with_values) == before


def test_only_the_configuration_is_merged(cato, adopted):
    """The human's decision in HL-50: another rule changed on both sides has to be read."""
    text = (adopted / FLOW).read_text(encoding="utf-8")
    (adopted / FLOW).write_text("ours, far from Cato's change\n" + text, encoding="utf-8")
    _commit(adopted, "customise")
    new = _release(cato, "9.0", {FLOW: "\nnew rule\n"})
    before = _snapshot(adopted)
    out = _run(cato, adopted, "--update", "--to", new, "--apply")
    assert out.returncode == 1 and FLOW in out.stderr
    assert _snapshot(adopted) == before


def test_uncommitted_values_in_a_file_merged_by_hand_stop_the_update(cato, with_values):
    """They are not what an interrupted update left, and undoing the update would lose them."""
    new = _release(cato, "9.0", {CONFIG: "\nnew rule\n"})
    text = _merged(cato, new).replace(OWN, OWN + "\n- Not committed yet")
    (with_values / CONFIG).write_text(text, encoding="utf-8")
    before = _snapshot(with_values)
    out = _run(cato, with_values, "--update", "--to", new, "--apply")
    assert out.returncode == 1 and CONFIG in out.stderr
    assert _snapshot(with_values) == before


def test_the_same_line_changed_on_both_sides_still_stops(cato, with_values):
    text = (cato / CONFIG).read_text(encoding="utf-8")
    (cato / CONFIG).write_text(text.replace(LIMIT, LIMIT.replace("2", "1")), encoding="utf-8")
    new = _release(cato, "9.0", {CHECK: "# new\n"})
    before = _snapshot(with_values)
    out = _run(cato, with_values, "--update", "--to", new, "--apply")
    assert out.returncode == 1 and CONFIG in out.stderr
    assert _snapshot(with_values) == before
    out = _run(cato, with_values, "--update", "--to", new, "--keep", CONFIG, "--apply")
    assert out.returncode == 0, out.stderr
    assert TUNED in (with_values / CONFIG).read_text(encoding="utf-8")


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


# --- found in review --------------------------------------------------------------

DRIVER = """
import os, signal, sys
sys.path.insert(0, sys.argv[1])
import project_status
how, number, count = sys.argv[2], int(sys.argv[3]), 0
signal.signal(signal.SIGINT, signal.default_int_handler)  # ignored in background jobs
def wrap(real):
    def step(*args, **kwargs):
        global count
        count += 1
        if count == number and how == "before":
            os._exit(9)
        result = real(*args, **kwargs)
        if count == number:
            if how == "after":
                os._exit(9)
            if how == "ctrl-c":
                signal.raise_signal(signal.SIGINT)
            if how == "edit":
                open(sys.argv[4], "a").write("typed meanwhile")
        return result
    return step
for name in ("replace", "unlink", "chmod", "mkdir"):
    setattr(os, name, wrap(getattr(os, name)))
sys.exit(project_status.main(sys.argv[5:]))
"""


def _driven(cato, how, number, target, *args):
    """The real command, with something happening at its n-th change on disk."""
    return subprocess.run([sys.executable, "-B", "-c", DRIVER, str(cato / "tooling"), how, str(number),
                           str(target), *map(str, args)], capture_output=True, text=True)


SEVERAL = {FLOW: "new\n", ADDED: "new\n", ".claude/skills/extra/run.sh": "new\n", REMOVED: None,
           CHECK: "# new\n"}


def _several(cato):
    (cato / ".claude/skills/extra").mkdir()
    (cato / ".claude/skills/extra/run.sh").write_text("")
    (cato / ".claude/skills/extra/run.sh").chmod(0o755)
    return _release(cato, "9.0", SEVERAL)


@pytest.mark.parametrize("how", ["before", "after"])
def test_killed_at_any_point_it_is_finished_by_running_it_again(cato, adopted, tmp_path, how):
    new = _several(cato)
    whole = shutil.copytree(adopted, tmp_path / "whole", symlinks=True)
    assert _run(cato, whole, "--update", "--to", new, "--apply").returncode == 0
    for number in range(1, 40):
        cut = shutil.copytree(adopted, tmp_path / f"cut{number}", symlinks=True)
        out = _driven(cato, how, number, "-", cut, "--update", "--to", new, "--apply")
        if out.returncode == 0:
            break
        assert out.returncode == 9, out.stderr
        again = _driven(cato, "never", 0, "-", cut, "--update", "--to", new, "--apply")
        assert again.returncode == 0, again.stderr
        assert _contents(cut) == _contents(whole), number
        assert os.name == "nt" or os.access(cut / ".claude/skills/extra/run.sh", os.X_OK), number
    assert number > 8


def test_after_an_interruption_the_undo_advice_covers_both_runs(cato, adopted):
    new = _several(cato)
    before = _contents(adopted)
    assert _driven(cato, "after", 4, "-", adopted, "--update", "--to", new, "--apply").returncode == 9
    assert _changed(before, _contents(adopted))
    out = _run(cato, adopted, "--update", "--to", new, "--apply")
    assert out.returncode == 0, out.stderr
    lines = [l.strip() for l in out.stdout.splitlines()]
    subprocess.run(next(l for l in lines if l.startswith("git checkout HEAD -- ")), shell=True,
                   cwd=adopted, check=True, capture_output=True)
    for path in next(l for l in lines if l.startswith("delete: "))[len("delete: "):].split(", "):
        (adopted / path).unlink()
    assert _contents(adopted) == before


def test_a_leftover_temporary_file_is_announced(cato, adopted):
    _release(cato, "9.0", {CHECK: "# new\n"})
    (adopted / (FLOW + ".cato-tmp")).write_text("half")
    assert FLOW + ".cato-tmp" in _run(cato, adopted, "--update").stdout


def test_ctrl_c_puts_everything_back_and_says_so(cato, adopted):
    new, before = _several(cato), _contents(adopted)
    out = _driven(cato, "ctrl-c", 4, "-", adopted, "--update", "--to", new, "--apply")
    assert out.returncode == 4 and "as it was" in out.stderr and "Traceback" not in out.stderr
    assert _contents(adopted) == before


def test_an_edit_made_during_the_update_is_not_overwritten(cato, adopted):
    new, before = _several(cato), _contents(adopted)
    out = _driven(cato, "edit", 1, adopted / CHECK, adopted, "--update", "--to", new, "--apply")
    assert out.returncode == 4 and CHECK in out.stderr
    after = _contents(adopted)
    assert _changed(before, after) == {CHECK} and after[CHECK].endswith(b"typed meanwhile")


@pytest.mark.parametrize("path", [CHECK, ".framework-version", MANIFEST])
def test_committed_with_other_content_is_not_enough(cato, adopted, path):
    good = (adopted / path).read_bytes()
    (adopted / path).write_text("something else\n")
    _commit(adopted, "other content")
    (adopted / path).write_bytes(good)
    new = _release(cato, "9.0", {CHECK: "# new\n"})
    before = _snapshot(adopted)
    out = _run(cato, adopted, "--update", "--to", new, "--apply")
    assert out.returncode == 1 and path in out.stderr
    assert _snapshot(adopted) == before


def test_a_version_file_that_contradicts_the_manifest_stops_the_update(cato, adopted):
    (adopted / ".framework-version").write_text("0.7.0\n")
    _commit(adopted, "version by hand")
    new = _release(cato, "9.0", {CHECK: "# new\n"})
    before = _snapshot(adopted)
    out = _run(cato, adopted, "--update", "--to", new, "--apply")
    assert out.returncode == 1 and ".framework-version" in out.stderr
    assert _snapshot(adopted) == before


def test_the_installed_version_is_up_to_date_whatever_commit_was_used(cato, adopted):
    _release(cato, "9.0", {CHECK: "# new\n"})
    (cato / "README.md").write_text("docs\n")
    later = _commit(cato, "docs")
    assert _run(cato, adopted, "--update", "--to", later, "--apply").returncode == 0
    out = _run(cato, adopted, "--update", "--to", "9.0")
    assert out.returncode == 0 and "up to date" in out.stdout.lower()


@needs_modes
def test_a_file_that_becomes_executable_in_cato_does_in_the_project(cato, adopted):
    (cato / CHECK).chmod(0o755)
    new = _release(cato, "9.0", {})
    assert not os.access(adopted / CHECK, os.X_OK)
    out = _run(cato, adopted, "--update", "--to", new, "--apply")
    assert out.returncode == 0 and CHECK in out.stdout and os.access(adopted / CHECK, os.X_OK)
    assert "up to date" in _run(cato, adopted, "--update").stdout.lower()


@needs_modes
def test_an_unreadable_file_is_a_read_error_even_if_cato_did_not_change_it(cato, adopted):
    new = _release(cato, "9.0", {CHECK: "# new\n"})
    before = (adopted / CHECK).read_bytes()
    (adopted / FLOW).chmod(0)
    try:
        for args in ((), ("--to", new, "--apply")):
            out = _run(cato, adopted, "--update", *args)
            assert out.returncode == 4 and FLOW in out.stdout + out.stderr
    finally:
        (adopted / FLOW).chmod(0o644)
    assert (adopted / CHECK).read_bytes() == before


def test_a_file_where_cato_needs_a_folder_stops_the_preview(cato, adopted):
    (adopted / ".claude/skills/extra").write_text("mine\n")
    _commit(adopted, "mine")
    _several(cato)
    out = _run(cato, adopted, "--update")
    assert out.returncode == 1 and ".claude/skills/extra/run.sh" in out.stderr


def test_the_printed_command_works_from_anywhere(cato, adopted, tmp_path):
    _release(cato, "9.0", {CHECK: "# new\n"})
    out = subprocess.run(["bash", "cato repo/update.sh", "my project", "--update"], cwd=tmp_path,
                         capture_output=True, text=True)
    command = next(l for l in out.stdout.splitlines() if l.endswith("--apply")).strip()
    (tmp_path / "elsewhere").mkdir()
    done = subprocess.run(["bash", "-c", "bash " + command], cwd=tmp_path / "elsewhere",
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert (adopted / CHECK).read_text(encoding="utf-8").endswith("# new\n")


@pytest.mark.skipif(os.name == "nt", reason="uses a shell script as the ssh command")
@pytest.mark.parametrize("missing", ["blob", "tree"])
def test_git_in_the_project_never_runs_what_it_configures(cato, adopted, tmp_path, missing):
    """A partial clone asks its remote for missing objects, through the project's ssh command."""
    ran, script = tmp_path / "ran", tmp_path / "ssh.sh"
    script.write_text(f"#!/bin/sh\ntouch '{ran}'\nexit 1\n")
    script.chmod(0o755)
    for key, value in (("core.repositoryFormatVersion", "1"), ("extensions.partialClone", "origin"),
                       ("remote.origin.url", "ssh://example.invalid/x"),
                       ("remote.origin.promisor", "true"), ("protocol.ssh.allow", "always"),
                       ("core.sshCommand", str(script))):
        _git(adopted, "config", key, value)
    lost = _git(adopted, "rev-parse", f"HEAD:{CHECK if missing == 'blob' else 'tooling'}")
    (adopted / ".git/objects" / lost[:2] / lost[2:]).unlink()
    _release(cato, "9.0", {CHECK: "# new\n"})
    out = _run(cato, adopted, "--update")
    assert not ran.exists() and "could not finish" not in out.stderr
    # The commit names the content of a missing file; without its folder nothing can be said.
    assert out.returncode == (0 if missing == "blob" else 1)


# --- found in the second review ---------------------------------------------------


def _undo_as_printed(project, text):
    lines = [l.strip() for l in text.splitlines()]
    commands = [l for l in lines if l.startswith(("git checkout ", "git rm "))]
    assert commands
    for command in commands:
        subprocess.run(command, shell=True, cwd=project, check=True, capture_output=True)
    for line in lines:
        if line.startswith("delete: "):
            for path in line[len("delete: "):].split(", "):
                (project / path).unlink()


@pytest.mark.parametrize("cut", range(1, 12))  # 11: the manifest, the last one
def test_the_printed_undo_leaves_git_clean_wherever_the_first_run_stopped(cato, adopted, cut):
    (cato / FLOW).chmod(0o755)  # only its mode changes
    new = _release(cato, "9.0", {ADDED: "new\n", REMOVED: None, CHECK: "# new\n"})
    _driven(cato, "after", cut, "-", adopted, "--update", "--to", new, "--apply")
    out = _run(cato, adopted, "--update", "--to", new, "--apply")
    assert out.returncode == 0, out.stderr
    if "Up to date" not in out.stdout:
        _undo_as_printed(adopted, out.stdout)
        assert _git(adopted, "status", "--porcelain") == ""


@pytest.mark.parametrize("how", ["keep", "already there"])
def test_no_temporary_file_survives_a_finished_update(cato, adopted, how):
    new = _release(cato, "9.0", {FLOW: "new\n", CHECK: "# new\n"})
    left = adopted / (FLOW + ".cato-tmp")
    left.write_text("half")
    if how == "already there":
        shutil.copyfile(cato / FLOW, adopted / FLOW)
    extra = ["--keep", FLOW] if how == "keep" else []
    assert _run(cato, adopted, "--update", "--to", new, *extra, "--apply").returncode == 0
    assert not left.exists()
    left.write_text("half")  # nothing to update any more: named, and cleaned by --apply
    assert left.name in _run(cato, adopted, "--update").stdout and left.exists()
    assert _run(cato, adopted, "--update", "--to", new, "--apply").returncode == 0
    assert not left.exists()


def test_ctrl_c_after_the_last_write_still_explains_how_to_undo(cato, adopted):
    new = _release(cato, "9.0", {CHECK: "# new\n"})
    before = _contents(adopted)
    late = DRIVER.replace("sys.exit(", """import project_update
real = project_update.undo_advice
def advice(plan):
    signal.raise_signal(signal.SIGINT)
    return real(plan)
project_update.undo_advice = advice
sys.exit(""")
    out = subprocess.run([sys.executable, "-B", "-c", late, str(cato / "tooling"), "never", "0", "-",
                          str(adopted), "--update", "--to", new, "--apply"],
                         capture_output=True, text=True)
    assert out.returncode == 0 and "Traceback" not in out.stderr
    _undo_as_printed(adopted, out.stdout)
    assert _contents(adopted) == before


@needs_modes
def test_putting_back_respects_an_edit_made_meanwhile(cato, adopted):
    new = _release(cato, "9.0", {ADDED: "new\n", FLOW: "new\n", CHECK: "# new\n"})
    before = _contents(adopted)
    (adopted / "tooling").chmod(0o555)
    try:  # changes on disk: chmod and replace of helper.md, then of flow.md
        out = _driven(cato, "edit", 4, adopted / FLOW, adopted, "--update", "--to", new, "--apply")
    finally:
        (adopted / "tooling").chmod(0o755)
    assert out.returncode == 4 and FLOW in out.stderr and "Everything is as it was" not in out.stderr
    after = _contents(adopted)
    assert _changed(before, after) == {FLOW} and after[FLOW].endswith(b"typed meanwhile")


@needs_modes
def test_putting_back_includes_the_mode(cato, adopted):
    (cato / FLOW).chmod(0o755)
    new = _release(cato, "9.0", {CHECK: "# new\n"})
    (adopted / "tooling").chmod(0o555)
    try:
        assert _run(cato, adopted, "--update", "--to", new, "--apply").returncode == 4
    finally:
        (adopted / "tooling").chmod(0o755)
    assert not os.access(adopted / FLOW, os.X_OK)


@pytest.mark.parametrize("staged", ["other content", "removal"])
def test_staged_work_on_a_file_it_would_change_stops_the_update(cato, adopted, staged):
    good = (adopted / CHECK).read_bytes()
    if staged == "removal":
        _git(adopted, "rm", "-q", "--cached", CHECK)
    else:
        (adopted / CHECK).write_text("staged\n")
        _git(adopted, "add", CHECK)
        (adopted / CHECK).write_bytes(good)
    new = _release(cato, "9.0", {CHECK: "# new\n"})
    before = _contents(adopted), _git(adopted, "diff", "--cached")
    out = _run(cato, adopted, "--update", "--to", new, "--apply")
    assert out.returncode == 1 and CHECK in out.stderr
    assert (_contents(adopted), _git(adopted, "diff", "--cached")) == before


def test_a_windows_checkout_can_be_updated(cato, adopted):
    """CRLF on disk, LF in the commit: what core.autocrlf leaves."""
    for path in (CHECK, ".framework-version", MANIFEST):
        file = adopted / path
        file.write_bytes(file.read_bytes().replace(b"\n", b"\r\n"))
    new = _release(cato, "9.0", {CHECK: "# new\n"})
    out = _run(cato, adopted, "--update", "--to", new, "--apply")
    assert out.returncode == 0, out.stderr
    assert _status(cato, adopted)[0] == 0


def test_a_version_means_its_first_commit_after_the_base(cato, tmp_path):
    """The version was first declared in a branch that the installed base does not include."""
    main = _git(cato, "rev-parse", "--abbrev-ref", "HEAD")
    _git(cato, "checkout", "-q", "-b", "side")
    _release(cato, "9.0", {CHECK: "# new\n"})
    _git(cato, "checkout", "-q", main)
    _release(cato, "8.0", {})
    project = _install(cato, tmp_path / "other project")
    assert _run(cato, project, "--adopt").returncode == 0
    _commit(project, "adopt")
    _git(cato, "merge", "-q", "-s", "ours", "--no-commit", "side")
    _git(cato, "checkout", "side", "--", ".")
    merged = _commit(cato, "merge")
    out = _run(cato, project, "--update", "--to", "9.0")
    assert out.returncode == 0 and merged in out.stdout, out.stderr


# --- found in the third review ----------------------------------------------------


@pytest.mark.parametrize("git", ["none", "no commits"])
def test_without_a_commit_the_reason_given_is_the_real_one(cato, project, git):
    assert _run(cato, project, "--adopt").returncode == 0
    if git == "none":
        shutil.rmtree(project / ".git")
    _release(cato, "9.0", {ADDED: "new\n"})
    out = _run(cato, project, "--update")
    assert out.returncode == 1 and "last commit" in out.stdout and "staged" not in out.stdout


@needs_modes
def test_a_kept_file_that_only_becomes_executable_is_shown_as_kept(cato, adopted):
    (cato / FLOW).chmod(0o755)
    new = _release(cato, "9.0", {CHECK: "# new\n"})
    out = _run(cato, adopted, "--update", "--to", new, "--keep", FLOW, "--apply")
    assert out.returncode == 0 and not os.access(adopted / FLOW, os.X_OK)
    lines = [l.split()[0] for l in out.stdout.splitlines() if f" {FLOW}" in l]
    assert lines == ["keep"]  # and it is not in the undo advice


@pytest.mark.parametrize("interrupted", [False, True])
def test_the_printed_undo_also_works_after_git_add(cato, adopted, interrupted):
    new = _release(cato, "9.0", {ADDED: "new\n", REMOVED: None, CHECK: "# new\n"})
    if interrupted:
        _driven(cato, "after", 2, "-", adopted, "--update", "--to", new, "--apply")
        assert (adopted / ADDED).exists()
        _git(adopted, "add", "-A")
    out = _run(cato, adopted, "--update", "--to", new, "--apply")
    assert out.returncode == 0, out.stderr
    _git(adopted, "add", "-A")
    _undo_as_printed(adopted, out.stdout)
    assert _git(adopted, "status", "--porcelain") == ""


def test_staged_work_on_what_an_interrupted_run_did_stops_the_update(cato, adopted):
    new = _release(cato, "9.0", {FLOW: "new\n", CHECK: "# new\n"})
    (adopted / FLOW).write_text("staged\n")
    _git(adopted, "add", FLOW)
    shutil.copyfile(cato / FLOW, adopted / FLOW)
    before = _contents(adopted), _git(adopted, "diff", "--cached")
    out = _run(cato, adopted, "--update", "--to", new, "--apply")
    assert out.returncode == 1 and FLOW in out.stderr
    assert (_contents(adopted), _git(adopted, "diff", "--cached")) == before


@needs_modes
def test_putting_back_a_replaced_file_keeps_its_mode(cato, adopted):
    (adopted / FLOW).chmod(0o755)
    _commit(adopted, "mode")
    new, before = _release(cato, "9.0", {FLOW: "new\n", CHECK: "# new\n"}), _contents(adopted)
    (adopted / "tooling").chmod(0o555)
    try:
        assert _run(cato, adopted, "--update", "--to", new, "--apply").returncode == 4
    finally:
        (adopted / "tooling").chmod(0o755)
    assert _contents(adopted) == before
    assert os.stat(adopted / FLOW).st_mode & 0o777 == 0o755
