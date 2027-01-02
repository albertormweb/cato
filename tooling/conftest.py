"""The Stop hook of Cato runs this suite with the session's CLAUDE_PROJECT_DIR. Inherited by the
hooks that the tests start, it would make them check Cato itself instead of the invented project."""

import pytest


@pytest.fixture(autouse=True)
def no_project_of_the_session(monkeypatch):
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)


@pytest.fixture(autouse=True)
def no_git_maintenance_in_the_background(monkeypatch):
    """After a commit, Git may repack the repository in the background, and cloning it at that moment fails."""
    for name, value in (("COUNT", "1"), ("KEY_0", "maintenance.auto"), ("VALUE_0", "false")):
        monkeypatch.setenv(f"GIT_CONFIG_{name}", value)
