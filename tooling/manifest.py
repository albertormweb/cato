"""The adoption manifest: which Cato a project was installed from (spec 0003).

It records what Cato shipped, not how the project looks today, so later changes in the
project do not alter it. No dates, absolute paths or project files.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

NAME = ".cato-manifest.json"
FORMAT = 1
PRESENCE = ("present", "absent")


def build(version: str, commit: str, framework: dict[str, str], shared: list[str],
          template: dict[str, str]) -> dict:
    return {"manifest": FORMAT, "version": version, "reference": commit,
            "framework": framework, "shared": sorted(shared), "template": template}


def parse(data: bytes) -> dict | None:
    try:
        found = json.loads(data.decode("utf-8"))
    except (ValueError, RecursionError):
        return None
    return found if isinstance(found, dict) else None


def same_installation(found: dict, expected: dict) -> bool:
    """Equal except for the commit's name, which the caller checks, and for whether the
    optional template was there on the day of the adoption."""
    template = found.get("template")
    if not isinstance(template, dict) or template.keys() != expected["template"].keys():
        return False
    if any(value not in PRESENCE for value in template.values()):
        return False
    skip = ("reference", "template")
    return ({k: v for k, v in found.items() if k not in skip}
            == {k: v for k, v in expected.items() if k not in skip})


def render(content: dict) -> bytes:
    return (json.dumps(content, indent=2, sort_keys=True) + "\n").encode("utf-8")


def create(project: Path, content: dict) -> None:
    """Write a new manifest. Never replaces a file or writes through a link."""
    path = project / NAME
    with open(path, "xb") as fh:  # fails if anything, even a dangling link, is there
        try:
            fh.write(render(content))
            fh.flush()
        except OSError:
            os.unlink(path)
            raise
