"""Spec 0014: a project installed with Cato has the security checklist."""

import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
pending = pytest.mark.xfail(strict=True, reason="spec 0014, not built yet")
CLASSES = ("IDOR", "SSTI", "SSRF", "SQL injection", "Command injection", "XSS", "CSRF", "XXE", "JWT", "SAML",
           "IAM", "deserialization", "Credentials", "path")


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    target = tmp_path_factory.mktemp("new") / "web"
    subprocess.run(["bash", str(ROOT / "setup.sh"), str(target), "--name", "Web", "--stack", "Python", "--check", ""],
                   check=True, capture_output=True)
    return target


def _text(path: Path) -> str:
    return re.sub(r"\s+", " ", path.read_text(encoding="utf-8"))


@pending
def test_a_new_project_gets_the_checklist_with_its_first_rule(project):
    text = _text(project / ".claude/security.md")
    assert text.index("Never attack a system") < text.index("| Class")
    assert [c for c in CLASSES if c not in text] == []


@pending
@pytest.mark.parametrize("name", ["reviewer", "auditor"])
def test_the_checkers_of_the_project_point_to_it(project, name):
    assert ".claude/security.md" in _text(project / f".claude/agents/{name}.md")


@pending
def test_the_flow_asks_once_for_the_critical_areas(project):
    assert "<none yet>" in _text(project / ".claude/flow.md")


def test_the_project_starts_with_its_own_empty_critical_areas(project):
    areas = _text(project / ".claude/config.md").split("### Critical areas")[1].split(" ## ")[0]
    assert areas.rstrip().endswith("- <none yet>")


def test_it_is_not_loaded_in_every_session(project):
    assert "@.claude/security.md" not in _text(project / "CLAUDE.md")
