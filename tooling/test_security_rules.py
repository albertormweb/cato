"""Spec 0014: a project installed with Cato has the security rules.

They are instructions, so this checks that they arrive and say one thing. Whether an agent
applies them is measured in `benchmarks/security/PROTOCOL.md`.
"""

import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def project(tmp_path_factory):
    target = tmp_path_factory.mktemp("new") / "web"
    subprocess.run(["bash", str(ROOT / "setup.sh"), str(target), "--name", "Web", "--stack", "Python", "--check", ""],
                   check=True, capture_output=True)
    return target


def _text(path: Path) -> str:
    return re.sub(r"\s+", " ", path.read_text(encoding="utf-8"))


def _security(project):
    return _text(project / ".claude/config.md").split("### Security findings")[1].split(" ## ")[0]


@pytest.mark.parametrize("sentence", [
    "Nobody attacks a system to check a finding. The `reviewer` and the `auditor` confirm it by reading the code, or "
    "with an ordinary test on the project's own copy on this computer, with invented data:",
    "or send a quote or a tag and see whether it is rejected. Never against a real site, a shared environment or "
    "somebody else's system, not even once.",
    'A high or medium one that cannot be confirmed that way is reported as "unconfirmed, needs a manual test", with '
    "the reason. It blocks like any other until the code is corrected or the human accepts it in the ledger. "
    "Only the human does the manual test.",
])
def test_how_far_a_checker_may_go(project, sentence):
    assert sentence in _security(project)


@pytest.mark.parametrize("name, sentence", [
    ("reviewer", '`.claude/config.md`, "Security findings". One that the human accepted in the ledger (`HL-<n>`) no longer blocks.'),
    ("auditor", 'How far you may go to confirm a security one: `.claude/config.md`, "Security findings".'),
])
def test_both_checkers_point_to_it(project, name, sentence):
    assert sentence in _text(project / f".claude/agents/{name}.md")


def test_the_flow_asks_once_and_writes_only_what_the_human_answers(project):
    before_code = _text(project / ".claude/flow.md").split("## 2. Before writing code")[1].split("## 3. Build")[0]
    assert ('If "Critical areas" in `config.md` still says `<none yet>`, propose a list from the code and ask with the '
            "same questions. Write the answer there, also when it is `none`, citing its `HL-<n>`: that answer is the "
            "approval to change the file. Then size the spec again. With no answer, leave it as it is.") in before_code


@pytest.mark.parametrize("sentence", [
    'If "Critical areas" in `.claude/config.md` still says `<none yet>`, propose a list from the code and ask too. The '
    "answer, also `none`, is the approval to write it there, citing its `HL-<n>`; then size the spec again. With no "
    "answer, leave the file as it is.",
    "read the code or run an ordinary test on the project's own local copy with invented data, never against a real "
    "site, a shared environment or somebody else's system. A high or medium one that cannot be confirmed blocks until it "
    "is corrected or the human accepts it",
])
def test_the_portable_rules_say_the_same(sentence):
    assert sentence in _text(ROOT / "AGENTS.md")


def test_the_project_starts_with_its_own_empty_critical_areas(project):
    areas = _text(project / ".claude/config.md").split("### Critical areas")[1].split(" ## ")[0]
    assert areas.rstrip().endswith("- <none yet>")
