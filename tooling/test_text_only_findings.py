"""Spec 0008: on size L, a low finding about text alone does not block.

The rules are instructions, so this checks that they say one thing in one place. Whether
an agent applies them is measured in `benchmarks/text-only/PROTOCOL.md`.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
pending = pytest.mark.xfail(strict=True, reason="spec 0008 is not built yet")


def _text(path: str) -> str:
    return re.sub(r"\s+", " ", (ROOT / path).read_text(encoding="utf-8"))


@pending
def test_config_defines_text_only_and_what_still_blocks():
    config = _text(".claude/config.md")
    assert "### Text-only findings" in config
    section = config.split("### Text-only findings")[1].split(" ## ")[0]
    for part in ("run", "user", "privacy", "rule", "human decision", "code or a test", "not sure"):
        assert part in section, f"the definition does not mention: {part}"


@pending
@pytest.mark.parametrize("path", [".claude/agents/reviewer.md", ".claude/agents/auditor.md",
                                  ".claude/flow.md"])
def test_checkers_and_flow_point_to_the_definition(path):
    assert '"Text-only findings"' in _text(path)


@pending
def test_no_document_says_that_on_l_everything_blocks():
    stale = re.compile(r"on L,? every finding blocks|any finding on L\.|any on L\)", re.IGNORECASE)
    paths = [".claude/config.md", ".claude/agents/reviewer.md", ".claude/agents/auditor.md",
             ".claude/flow.md", "AGENTS.md", "README.md", "DESIGN.md", "docs/CONCEPTS.md"]
    assert [p for p in paths if stale.search(_text(p))] == []
