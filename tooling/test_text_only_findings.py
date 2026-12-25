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


@pytest.mark.parametrize("path, sentence", [
    (".claude/config.md", "on L, low ones block too, except the text-only ones"),
    (".claude/config.md", "its help (a changelog is not)"),
    (".claude/config.md", "those of every earlier HANDOFF of the same spec, `reviewer` or `auditor`"),
    (".claude/config.md", "Those that the `auditor` finds itself do not block"),
    (".claude/agents/reviewer.md", "on L, any finding except the text-only ones"),
    (".claude/agents/reviewer.md", "write `text-only=<n>` in the HANDOFF `summary`, also when it is 0"),
    (".claude/agents/auditor.md", "on L, any except the text-only ones"),
    (".claude/agents/auditor.md", "text-only ones on L, do not block"),
    (".claude/agents/auditor.md", "For each of those HANDOFFs in `memory/agent-log.md`, compare its `text-only=<n>`"),
    (".claude/agents/auditor.md", "One missing or not corrected blocks: REJECT"),
    (".claude/flow.md", "On L low ones block too, except the text-only ones"),
    (".claude/flow.md", "correct those before the `auditor` runs"),
    (".claude/flow.md", "text-only findings of every earlier HANDOFF of the spec, copied word for word"),
    (".claude/flow.md", "on L, every text-only finding is corrected"),
    ("AGENTS.md", "the auditor rejects if one is missing or uncorrected"),
])
def test_each_file_says_the_rule_the_right_way_round(path, sentence):
    assert sentence in _text(path)


@pytest.mark.parametrize("path", [".claude/agents/reviewer.md", ".claude/agents/auditor.md",
                                  ".claude/flow.md"])
def test_checkers_and_flow_point_to_the_definition(path):
    assert '"Text-only findings"' in _text(path)


def test_no_document_says_that_on_l_everything_blocks():
    stale = re.compile(r"on L,? every finding blocks|any finding on L\.|any on L\)", re.IGNORECASE)
    paths = [".claude/config.md", ".claude/agents/reviewer.md", ".claude/agents/auditor.md",
             ".claude/flow.md", "AGENTS.md", "README.md", "DESIGN.md", "docs/CONCEPTS.md"]
    assert [p for p in paths if stale.search(_text(p))] == []
