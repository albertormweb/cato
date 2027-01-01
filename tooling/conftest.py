"""The Stop hook of Cato runs this suite with the session's CLAUDE_PROJECT_DIR. Inherited by the
hooks that the tests start, it would make them check Cato itself instead of the invented project."""

import pytest


@pytest.fixture(autouse=True)
def no_project_of_the_session(monkeypatch):
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
