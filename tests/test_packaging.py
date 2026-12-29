"""Install paths other than sync.py: `npx skills` reads frontmatter as strict YAML and marketplace.json groups."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import lint_skills  # noqa: E402

SKILLS = sorted(p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md"))


@pytest.mark.parametrize("value", ["any work: all of it", "text # comment", "ends with:", "[list]", "*alias"])
def test_values_that_break_yaml_are_reported(value: str) -> None:
    assert lint_skills.yaml_unsafe(value)


@pytest.mark.parametrize("value", ["Use when writing C# code.", "tags like @vX.Y.Z", '"quoted: fine"'])
def test_safe_values_pass(value: str) -> None:
    assert not lint_skills.yaml_unsafe(value)


def test_marketplace_groups_cover_each_skill_once() -> None:
    market = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
    listed = [s.removeprefix("./skills/") for p in market["plugins"] for s in p["skills"]]
    assert sorted(listed) == SKILLS
