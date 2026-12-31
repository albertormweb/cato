"""Spec 0013: on size L, a low finding that only improves a test does not block.

The rules are instructions, so this checks that they say one thing in one place. Whether
an agent applies them is measured in `benchmarks/test-only/PROTOCOL.md`.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
pending = pytest.mark.xfail(strict=True, reason="spec 0013, not built yet")


def _text(path: str) -> str:
    return re.sub(r"\s+", " ", (ROOT / path).read_text(encoding="utf-8"))


@pending
def test_config_defines_test_only_and_what_still_blocks():
    section = _text(".claude/config.md").split("### Test-only findings")[1].split(" ## ")[0]
    for part in ("only tests change", "privacy, money, security or loss of data",
                 "If the checker is not sure, it is not test-only", "none may be left uncorrected"):
        assert part in section, f"the rule does not say: {part}"


@pending
@pytest.mark.parametrize("path", [".claude/agents/reviewer.md", ".claude/agents/auditor.md", ".claude/flow.md"])
def test_checkers_and_flow_point_to_the_definition(path):
    assert '"Test-only findings"' in _text(path)


@pending
@pytest.mark.parametrize("path", [".claude/config.md", ".claude/agents/reviewer.md", ".claude/agents/auditor.md"])
def test_they_are_counted_so_none_is_lost(path):
    assert "test-only=<n>" in _text(path)


@pending
def test_the_portable_rules_say_it_too():
    assert "test-only" in _text("AGENTS.md")


def test_low_findings_about_the_product_still_block_on_l():
    assert "on L, low ones block too, except" in _text(".claude/config.md")
