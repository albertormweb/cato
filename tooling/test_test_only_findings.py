"""Spec 0013: on size L, a low finding that only improves a test does not block.

The rules are instructions, so this checks that they say one thing in one place. Whether
an agent applies them is measured in `benchmarks/test-only/PROTOCOL.md`.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _text(path: str) -> str:
    return re.sub(r"\s+", " ", (ROOT / path).read_text(encoding="utf-8"))


def test_config_defines_test_only_and_what_still_blocks():
    section = _text(".claude/config.md").split("### Test-only findings")[1].split(" ## ")[0]
    for part in ("when the product is right and only tests change to correct it",
                 "It is not test-only if the test covers privacy, money, security or loss of data, or if the product, "
                 "its data or a step that someone runs must change too, or might have to",
                 "If the checker is not sure, it is not test-only",
                 "On L they do not block, but none may be left uncorrected",
                 "must see the corrected test fail",
                 "it goes back to the `reviewer`",
                 "On S and M they are low findings like any other"):
        assert part in section, f"the rule does not say: {part}"


@pytest.mark.parametrize("path", [".claude/agents/reviewer.md", ".claude/agents/auditor.md", ".claude/flow.md"])
def test_checkers_and_flow_point_to_the_definition(path):
    assert '"Test-only findings"' in _text(path)


@pytest.mark.parametrize("path", [".claude/config.md", ".claude/agents/reviewer.md", ".claude/agents/auditor.md"])
def test_they_are_counted_so_none_is_lost(path):
    assert "test-only=<n>" in _text(path)


def test_the_portable_rules_say_it_too():
    assert "test-only" in _text("AGENTS.md")


def test_the_auditor_tries_the_wrong_version():
    assert "in a scratch copy: the corrected test must fail" in _text(".claude/agents/auditor.md")


def test_low_findings_about_the_product_still_block_on_l():
    assert "on L, low ones block too, except" in _text(".claude/config.md")
