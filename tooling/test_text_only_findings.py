"""Spec 0008: on size L, a low finding about text alone does not block.

The rules are instructions, so this checks that they say one thing in one place. Whether
an agent applies them is measured in `benchmarks/text-only/PROTOCOL.md`.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _text(path: str) -> str:
    return re.sub(r"\s+", " ", (ROOT / path).read_text(encoding="utf-8"))


def test_config_defines_text_only_and_what_still_blocks():
    config = _text(".claude/config.md")
    section = config.split("### Text-only findings")[1].split(" ## ")[0]
    for sentence in (
        "A low finding is text-only when all it takes to correct it is to reword an explanation",
        "It is not text-only if the text: - is a command or a step",
        "- is shown to users in the product",
        "- concerns privacy, law or security",
        "- is a rule, a setting or a value",
        "- records or changes a human decision",
        "or if code or a test must change too, or might have to",
        "If the checker is not sure, it is not text-only",
        "On L they do not block, but none may be left uncorrected",
        "One missing from the list or not corrected blocks: REJECT",
    ):
        assert sentence in section, f"the rule no longer says: {sentence}"


def test_none_can_be_left_uncorrected_unnoticed():
    assert "`text-only=<n>`" in _text(".claude/agents/reviewer.md")
    auditor = _text(".claude/agents/auditor.md")
    assert "`text-only=<n>`" in auditor
    assert "One missing or not corrected blocks: REJECT" in auditor
    close = _text(".claude/flow.md").split("## 5. Close")[1]
    assert "on L, every text-only finding is corrected" in close


@pytest.mark.parametrize("path", [".claude/agents/reviewer.md", ".claude/agents/auditor.md",
                                  ".claude/flow.md"])
def test_checkers_and_flow_point_to_the_definition(path):
    assert '"Text-only findings"' in _text(path)


def test_no_document_says_that_on_l_everything_blocks():
    stale = re.compile(r"on L,? every finding blocks|any finding on L\.|any on L\)", re.IGNORECASE)
    paths = [".claude/config.md", ".claude/agents/reviewer.md", ".claude/agents/auditor.md",
             ".claude/flow.md", "AGENTS.md", "README.md", "DESIGN.md", "docs/CONCEPTS.md"]
    assert [p for p in paths if stale.search(_text(p))] == []
