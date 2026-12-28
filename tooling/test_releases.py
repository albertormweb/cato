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

pending = pytest.mark.xfail(strict=True, reason="spec 0011, not built yet")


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


@pending
def test_published_changes_without_a_version_are_announced_until_tagged(repo):
    assert _notice(repo) is None
    _change(repo, "app/main.py")
    _change(repo, "app/main.py", "README.md")
    notice = _notice(repo)
    assert "2 commits" in notice and "v1.0" in notice and "main" in notice
    _git(repo, "tag", "v1.1.0")
    assert _notice(repo) is None


@pending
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


@pending
def test_what_is_not_the_application_does_not_count(repo):
    _configure(repo, {**RELEASES, "not_application": ["scripts/deploy"]})
    for path in ("README.md", "app/notes.md", "docs/a.html", "tests/test_a.py", "specs/0001.md",
                 "memory/log.txt", ".claude/settings.txt", "tooling/check.py", ".framework-version",
                 ".cato-manifest.json", ".github/workflows/ci.yml", ".gitignore", "scripts/deploy/run.sh"):
        _change(repo, path)
    assert _notice(repo) is None
    _change(repo, "scripts/other.sh")
    assert "1 commit " in _notice(repo)


@pending
def test_a_tag_on_a_branch_merged_later_counts(repo):
    _git(repo, "switch", "-qc", "develop")
    _change(repo, "app/main.py")
    _git(repo, "tag", "v1.0.1")
    _git(repo, "switch", "-q", "main")
    _git(repo, "merge", "-q", "--no-ff", "--no-edit", "develop")
    assert _notice(repo) is None
    _change(repo, "app/main.py")
    assert "v1.0.1" in _notice(repo)


@pending
def test_a_project_without_versions_or_without_the_setting_hears_nothing(repo):
    _change(repo, "app/main.py")
    assert _notice(repo)
    for releases in (False, None):
        _configure(repo, releases)
        assert _notice(repo) is None


@pending
def test_a_tag_that_is_not_a_version_is_ignored(repo):
    _change(repo, "app/main.py")
    _git(repo, "tag", "vacation")
    _git(repo, "tag", "backup-2026")
    assert "v1.0" in _notice(repo)


@pending
def test_without_any_version_yet_it_says_so(repo):
    _git(repo, "tag", "-d", "v1.0")
    assert "no version" in _notice(repo)


@pending
def test_it_also_speaks_without_a_check_command(repo):
    _configure(repo, command=())
    _change(repo, "app/main.py")
    assert "1 commit " in _notice(repo, passes=False)


@pending
@pytest.mark.parametrize("releases", [True, "main", [], {}, {"branch": 3}, {"branch": "missing"},
                                      {"branch": "--all"},
                                      {**RELEASES, "not_application": "scripts"}])
def test_a_setting_that_cannot_be_used_is_said_and_does_not_fail(repo, releases):
    _configure(repo, releases)
    assert "releases" in _notice(repo)


@pending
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


@pending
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
