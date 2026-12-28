"""Spec 0011: a project's check says when published changes have no version.

Every test but the last runs `tooling/check.py` in a synthetic repository, as a user would.
"""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from test_project_status import cato, project  # noqa: F401 - fixtures
from test_project_update import CHECK, _release, _run, adopted  # noqa: F401 - adopted is a fixture

ROOT = Path(__file__).resolve().parents[1]
RELEASES = {"branch": "main", "version_file": "app/version.py", "github_release": False}


def _git(repo, *args):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com",
                           "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", *args],
                          cwd=repo, capture_output=True, text=True, check=True).stdout.strip()


def _change(repo, *paths):
    """One commit that touches these files."""
    for path in paths:
        target = repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("a", encoding="utf-8") as f:
            f.write("# change\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "change " + paths[0])


def _configure(repo, releases=RELEASES, command=(sys.executable, "-c", "print('ran')")):
    cfg = {"command": list(command), "known_failures": None}
    if releases is not None:
        cfg["releases"] = releases
    (repo / ".claude").mkdir(exist_ok=True)
    (repo / ".claude/check.json").write_text(json.dumps(cfg), encoding="utf-8")


def _notice(repo, passes=True):
    """The notice that the check prints, or None. It never changes the result."""
    out = subprocess.run([sys.executable, "tooling/check.py"], cwd=repo, capture_output=True, text=True)
    assert out.returncode == 0, out.stdout + out.stderr
    assert ("CHECK PASS" in out.stdout) == passes
    found = re.findall(r"^Release notice: .*$", out.stdout, re.MULTILINE)
    assert len(found) <= 1
    return found[0] if found else None


@pytest.fixture
def repo(tmp_path):
    """A project that published v1.0."""
    root = tmp_path / "repo"
    (root / "tooling").mkdir(parents=True)
    shutil.copy(ROOT / "tooling/check.py", root / "tooling/check.py")
    (root / ".gitignore").write_text(".claude/.check-state.json\n")
    _configure(root)
    _git(root, "init", "-q", "-b", "main")
    _change(root, "app/version.py")
    _git(root, "tag", "-a", "v1.0", "-m", "v1.0")
    return root


def test_published_changes_without_a_version_are_announced_until_tagged(repo):
    assert _notice(repo) is None
    _change(repo, "app/main.py")
    _change(repo, "app/main.py", "README.md")
    notice = _notice(repo)
    assert "2 commits" in notice and "v1.0" in notice and "main" in notice
    _git(repo, "tag", "v1.1.0")
    assert _notice(repo) is None


def test_only_the_publishing_branch_counts(repo, tmp_path):
    _git(repo, "switch", "-qc", "feature")
    _change(repo, "app/main.py")
    assert _notice(repo) is None
    _git(repo, "switch", "-q", "main")
    _git(repo, "merge", "-q", "--no-ff", "--no-edit", "feature")
    assert "1 commit " in _notice(repo)  # the merge itself does not count
    # What the remote has published counts, even if the local branch is behind.
    clone = tmp_path / "clone"
    _git(tmp_path, "clone", "-q", str(repo), str(clone))
    _git(clone, "reset", "-q", "--hard", "v1.0")
    assert "1 commit " in _notice(clone)


def test_what_is_not_the_application_does_not_count(repo):
    _configure(repo, {**RELEASES, "not_application": ["scripts/deploy"]})
    for path in ("README.md", "app/notes.md", "docs/a.html", "tests/test_a.py", "specs/0001.md",
                 "memory/log.txt", ".claude/settings.txt", "tooling/check.py", ".framework-version",
                 ".cato-manifest.json", ".github/workflows/ci.yml", ".gitignore", "scripts/deploy/run.sh"):
        _change(repo, path)
    assert _notice(repo) is None
    _change(repo, "scripts/other.sh")
    assert "1 commit " in _notice(repo)


def test_a_tag_on_a_branch_merged_later_counts(repo):
    _git(repo, "switch", "-qc", "develop")
    _change(repo, "app/main.py")
    _git(repo, "tag", "v1.0.1")
    _git(repo, "switch", "-q", "main")
    _git(repo, "merge", "-q", "--no-ff", "--no-edit", "develop")
    assert _notice(repo) is None
    _change(repo, "app/main.py")
    assert "v1.0.1" in _notice(repo)


def test_a_project_without_versions_or_without_the_setting_hears_nothing(repo):
    _change(repo, "app/main.py")
    assert _notice(repo)
    for releases in (False, None):
        _configure(repo, releases)
        assert _notice(repo) is None


def test_a_tag_that_is_not_a_version_is_ignored(repo):
    _change(repo, "app/main.py")
    _git(repo, "tag", "vacation")
    _git(repo, "tag", "backup-2026")
    assert "v1.0" in _notice(repo)


def test_without_any_version_yet_it_says_so(repo):
    _git(repo, "tag", "-d", "v1.0")
    assert "no version" in _notice(repo)


def test_it_also_speaks_without_a_check_command(repo):
    _configure(repo, command=())
    _change(repo, "app/main.py")
    assert "1 commit " in _notice(repo, passes=False)


@pytest.mark.parametrize("releases, about", [
    (True, "branch"), ("main", "branch"), ([], "branch"), ({}, "branch"), ({**RELEASES, "branch": 3}, "branch"),
    ({**RELEASES, "branch": "missing"}, "no branch missing"), ({**RELEASES, "branch": "--all"}, "no branch --all"),
    ({**RELEASES, "not_application": "scripts"}, "not_application"),
    ({**RELEASES, "not_application": ["../outside"]}, "paths")])
def test_a_setting_that_cannot_be_used_is_said_and_does_not_fail(repo, releases, about):
    _configure(repo, releases)
    notice = _notice(repo)
    assert "`releases` in .claude/check.json cannot be used" in notice and about in notice


@pytest.mark.skipif(shutil.which("bash") is None, reason="needs bash")
def test_an_update_of_cato_keeps_the_setting_and_the_notice_works(cato, adopted):  # noqa: F811
    _configure(adopted)
    _git(adopted, "branch", "-M", "main")
    _change(adopted, "app/version.py")
    _git(adopted, "tag", "v1.0")
    before = (adopted / ".claude/check.json").read_bytes()
    new = _release(cato, "9.0", {CHECK: "# new\n"})
    out = _run(cato, adopted, "--update", "--to", new, "--apply")
    assert out.returncode == 0, out.stderr
    assert (adopted / ".claude/check.json").read_bytes() == before
    _change(adopted, "app/main.py")
    assert "1 commit " in _notice(adopted)


def test_the_flow_states_the_rule_and_keeps_it_short():
    flow = (ROOT / ".claude/flow.md").read_text(encoding="utf-8")
    section = flow.split("\n## 6. Release\n")[1].split("\n## ")[0]
    assert len(section.split()) <= 170
    text = re.sub(r"\s+", " ", section)
    for sentence in (
        "`releases` in `.claude/check.json` names that branch",
        "Fix: 2.1.0 to 2.1.1. New feature: 2.2.0. Something breaks for its users: 3.0.0",
        "Specs published together are one version",
        "Only documents, tests, specs or a Cato update: none",
        "Before the merge, on the branch: the number and its entry in `CHANGELOG.md`",
        "After it: the tag `v<number>` on the published commit",
        "The request to merge names the version, the tag and the release",
        "the human's yes covers only what it names",
        '`"releases": false`: no versions here. No `releases`: ask the human before that merge',
    ):
        assert sentence in text, f"the rule no longer says: {sentence}"


def test_what_a_tag_of_another_branch_contains_has_a_version(repo):
    _change(repo, "app/main.py")
    _git(repo, "switch", "-qc", "develop")
    _change(repo, "app/other.py")
    _git(repo, "tag", "v1.1")
    _git(repo, "switch", "-q", "main")
    assert _notice(repo) is None
    _change(repo, "app/main.py")
    assert "1 commit on main changes the application since v1.0 " in _notice(repo)


def test_tests_do_not_count_wherever_they_are(repo):
    for path in ("web/tests/a.py", "test/a.py", "web/src/__tests__/a.js", "app/test_a.py", "app/a_test.py",
                 "web/a.test.ts", "web/a.spec.js"):
        _change(repo, path)
    assert _notice(repo) is None
    _change(repo, "app/latest_news.py")
    _change(repo, "app/contest/a.py")
    assert "2 commits" in _notice(repo)


@pytest.mark.parametrize("version_file", [None, 3, "", "app/missing.py", "app"])
def test_a_version_file_that_is_not_there_is_said(repo, version_file):
    releases = {k: v for k, v in RELEASES.items() if k != "version_file"}
    if version_file is not None:
        releases["version_file"] = version_file
    _configure(repo, releases)
    assert "version_file" in _notice(repo)


def test_the_final_version_is_named_not_its_candidate(repo):
    _git(repo, "tag", "v1.1-rc1")
    _git(repo, "tag", "v1.1")
    _change(repo, "app/main.py")
    assert "since v1.1 " in _notice(repo)


def test_every_version_counts_not_only_the_newest(repo):
    """Two versions on separate branches, both merged: neither contains the other."""
    for branch, tag in (("a", "v1.1"), ("b", "v2.0")):
        _git(repo, "switch", "-qc", branch, "v1.0")
        _change(repo, f"app/{branch}.py")
        _git(repo, "tag", tag)
    _git(repo, "switch", "-q", "main")
    for branch in ("a", "b"):
        _git(repo, "merge", "-q", "--no-ff", "--no-edit", branch)
    assert _notice(repo) is None


def test_a_merge_that_settles_a_conflict_does_not_count(repo):
    _git(repo, "switch", "-qc", "feature")
    (repo / "app/version.py").write_text("feature\n")
    _git(repo, "commit", "-qam", "feature")
    _git(repo, "switch", "-q", "main")
    (repo / "app/version.py").write_text("main\n")
    _git(repo, "commit", "-qam", "main")
    subprocess.run(["git", "merge", "-q", "feature"], cwd=repo, capture_output=True)
    (repo / "app/version.py").write_text("both\n")
    _git(repo, "commit", "-qam", "merge")
    assert "2 commits" in _notice(repo)


def test_a_failing_check_still_gives_the_notice(repo):
    _change(repo, "app/main.py")
    _configure(repo, command=(sys.executable, "-c", "raise SystemExit(1)"))
    out = subprocess.run([sys.executable, "tooling/check.py"], cwd=repo, capture_output=True, text=True)
    assert out.returncode == 1 and "CHECK FAIL" in out.stdout
    assert "Release notice: 1 commit " in out.stdout
