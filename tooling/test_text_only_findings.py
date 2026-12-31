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
    (".claude/config.md", "on L, low ones block too, except the text-only and test-only ones"),
    (".claude/config.md", "its help (a changelog is not)"),
    (".claude/config.md", "Those that the `auditor` finds itself do not block"),
    (".claude/agents/reviewer.md", "on L, any finding except the text-only and test-only ones"),
    (".claude/agents/reviewer.md", "write `text-only=<n>` and `test-only=<n>` in the HANDOFF `summary`, also when they are 0"),
    (".claude/agents/auditor.md", "on L, any except the text-only and test-only ones"),
    (".claude/agents/auditor.md", "text-only and test-only ones on L, do not block"),
    (".claude/agents/auditor.md", "For each of those HANDOFFs in `memory/agent-log.md`, compare its `text-only=<n>`"),
    (".claude/agents/auditor.md", "One missing or not corrected blocks: REJECT"),
    (".claude/flow.md", "On L low ones block too, except the text-only and test-only ones"),
    (".claude/flow.md", "correct those before the `auditor` runs"),
    (".claude/flow.md", "text-only and test-only findings of the spec's HANDOFFs, copied word for word from the log"),
    (".claude/flow.md", "on L, every text-only and test-only finding is corrected"),
    ("AGENTS.md", "the auditor rejects if one is missing or uncorrected"),
])
def test_each_file_says_the_rule_the_right_way_round(path, sentence):
    assert sentence in _text(path)


@pytest.mark.parametrize("path", [".claude/agents/reviewer.md", ".claude/agents/auditor.md",
                                  ".claude/flow.md"])
def test_checkers_and_flow_point_to_the_definition(path):
    assert '"Text-only findings"' in _text(path)


@pytest.mark.parametrize("path, sentence", [
    (".claude/flow.md", "On L, copy below the HANDOFF, word for word and as list items, the text-only and test-only "
                         "findings of that report, or all its low ones if the HANDOFF lacks either number, "
                         "`text-only=<n>` or `test-only=<n>`"),
    (".claude/flow.md", "When a task is raised to L, do it at once for its earlier HANDOFFs"),
    (".claude/config.md", "from the log, those of every HANDOFF of the same spec, `reviewer` or `auditor`, "
                          "after its last `auditor` APPROVE (all of them if there is none)"),
    (".claude/config.md", "3. For each of those HANDOFFs in `memory/agent-log.md`, the `auditor` compares"),
    (".claude/config.md", "Without that number, it uses `low=<n>`: every low finding of that HANDOFF "
                           "must be listed and corrected"),
    (".claude/config.md", "With neither, it blocks. One missing from the list or not corrected blocks"),
    (".claude/agents/auditor.md", "every HANDOFF of this spec, `reviewer` or `auditor`, after its last "
                                  "`auditor` APPROVE (all of them if there is none)"),
    (".claude/agents/auditor.md", "Without that number, use `low=<n>`: every low finding of that HANDOFF "
                                  "must be listed and corrected. With neither, it blocks"),
    ("docs/FIRST-PROJECT.md", "On S and M, low findings go to `TECH-DEBT.md`"),
])
def test_the_list_can_be_copied_from_the_log(path, sentence):
    assert sentence in _text(path)


@pytest.mark.parametrize("path, sentence", [
    (".claude/config.md", "goal, scope, decisions, acceptance checks, or a premise that would have changed"),
    (".claude/config.md", "in every round, also when it is 0"),
    (".claude/config.md", "A HANDOFF without the number is sent back"),
    (".claude/config.md", "copies into its task, word for word from the log"),
    (".claude/config.md", "One repeated in two rounds is copied twice"),
    (".claude/config.md", "and checks each correction in the files"),
    (".claude/config.md", "entry accepts its absence"),
    (".claude/agents/auditor.md", "check in the files that each is corrected"),
    (".claude/agents/auditor.md", "Read only headings, statuses and those numbers in the log"),
    (".claude/flow.md", "the `auditor`'s list comes from here, also in another session"),
    ("docs/FIRST-PROJECT.md", "On L they block too, except those about wording alone or about a test alone"),
    (".claude/config.md", "The writer corrects them all before the `auditor` runs"),
    (".claude/config.md", "If it rejects, step 2 covers them"),
    (".claude/config.md", "the closing message lists them as not checked again"),
    (".claude/config.md", "On S and M they are low findings like any other"),
    (".claude/agents/auditor.md", "the list is not evidence"),
    (".claude/agents/auditor.md", "Write `text-only=<n>` and `test-only=<n>` with the numbers of your own in the "
                                  "HANDOFF `summary`, also when they are 0"),
    (".claude/flow.md", "without another `reviewer` round"),
    ("AGENTS.md", "On L the auditor also gets the text-only and test-only findings of the earlier checks of the same spec "
                  "since its last approval. Keep their text in `memory/agent-log.md`"),
    ("AGENTS.md", "On L low ones block too, except the text-only and test-only ones"),
])
def test_wordings_whose_inversion_survived_the_reviews(path, sentence):
    assert sentence in _text(path)


def test_no_document_says_that_on_l_everything_blocks():
    stale = re.compile(r"on L,? every finding blocks|any finding on L\.|any on L\)", re.IGNORECASE)
    paths = [".claude/config.md", ".claude/agents/reviewer.md", ".claude/agents/auditor.md",
             ".claude/flow.md", "AGENTS.md", "README.md", "DESIGN.md", "docs/CONCEPTS.md"]
    assert [p for p in paths if stale.search(_text(p))] == []
