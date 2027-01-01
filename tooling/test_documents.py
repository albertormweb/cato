"""The public documents agree with the repository (spec 0024)."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
DOCUMENTS = [README, *sorted((ROOT / "docs").glob("*.md")), ROOT / "tooling/README.md", *sorted((ROOT / "pilot").glob("*.md"))]


def _read(path):
    return path.read_text(encoding="utf-8")


@pytest.mark.parametrize("path", DOCUMENTS, ids=lambda p: str(p.relative_to(ROOT)))
def test_every_internal_link_exists(path):
    links = re.findall(r"\]\((?!https?:|mailto:|#)([^)#\s]+)(?:#[^)]*)?\)", _read(path))
    assert [link for link in links if not (path.parent / link).exists()] == []


def test_every_path_named_in_the_readme_exists():
    named = re.findall(r"`((?:docs|specs|tooling|pilot|benchmarks|\.claude)/[\w./-]+)`", _read(README))
    assert named and [p for p in named if not (ROOT / p).exists()] == []


def test_the_readme_names_the_version_of_this_copy():
    assert _read(ROOT / ".framework-version").strip() in _read(README)


@pytest.mark.parametrize("path", DOCUMENTS, ids=lambda p: str(p.relative_to(ROOT)))
def test_every_script_in_a_code_block_exists_and_takes_those_options(path):
    wrong = []
    for block in re.findall(r"```bash\n(.*?)```", _read(path), re.S):
        for script, rest in re.findall(r"python3? (tooling/\w+\.py)([^\n#]*)", block):
            if not (ROOT / script).exists():
                wrong.append(script)
            else:
                source = _read(ROOT / script)
                wrong += [f"{script} {w}" for w in re.findall(r"--[\w-]+", rest) if f'"{w}"' not in source]
    assert wrong == []


@pytest.mark.xfail(strict=True, reason="spec 0024")
def test_the_readme_answers_what_a_new_user_asks():
    text = _read(README)
    needed = ("```mermaid", "./update.sh", "tooling/projects.py", "check.py --close", "tooling/costs.py", "pilot/README.md",
              "docs/EVIDENCE.md")
    assert [n for n in needed if n not in text] == [] and len(text.splitlines()) < 171  # the length of 0.13.0


@pytest.mark.xfail(strict=True, reason="spec 0024")
def test_the_evidence_page_says_what_can_and_cannot_be_checked():
    text = _read(ROOT / "docs/EVIDENCE.md").lower()
    assert all(n in text for n in ("git clone", "cannot be checked", "v0.9.0", "private"))
