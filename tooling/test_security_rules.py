"""Spec 0014: a project installed with Cato has the security rules.

They are instructions, so this checks that they arrive and say one thing. Whether an agent
applies them is measured in `benchmarks/security/PROTOCOL.md`.
"""

import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
pending = pytest.mark.xfail(strict=True, reason="spec 0014, not built yet")


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    target = tmp_path_factory.mktemp("new") / "web"
    subprocess.run(["bash", str(ROOT / "setup.sh"), str(target), "--name", "Web", "--stack", "Python", "--check", ""],
                   check=True, capture_output=True)
    return target


def _text(path: Path) -> str:
    return re.sub(r"\s+", " ", path.read_text(encoding="utf-8"))


@pending
@pytest.mark.parametrize("sentence", [
    "Nobody attacks a system to check a finding",
    "an ordinary test on the project's own copy on this computer, with invented data",
    "Never against a real site, a shared environment or somebody else's system",
    '"unconfirmed, needs a manual test"',
    "blocks like any other until the code is corrected or the human accepts it in the ledger",
    "Only the human does the manual test",
])
def test_how_far_a_checker_may_go(project, sentence):
    section = _text(project / ".claude/config.md").split("### Security findings")[1].split(" ## ")[0]
    assert sentence in section


@pending
@pytest.mark.parametrize("name", ["reviewer", "auditor"])
def test_both_checkers_point_to_it(project, name):
    assert '"Security findings"' in _text(project / f".claude/agents/{name}.md")


@pending
def test_the_flow_asks_once_for_the_critical_areas(project):
    before_code = _text(project / ".claude/flow.md").split("## 2. Before writing code")[1].split("## 3. Build")[0]
    for part in ("still says `<none yet>`", "propose a list from the code and ask", "also when it is `none`"):
        assert part in before_code


def test_the_project_starts_with_its_own_empty_critical_areas(project):
    areas = _text(project / ".claude/config.md").split("### Critical areas")[1].split(" ## ")[0]
    assert areas.rstrip().endswith("- <none yet>")
