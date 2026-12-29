#!/usr/bin/env python3
"""Lint the kit's skills, rules and agents. Exit 1 on any problem.

Checks
  skills  : frontmatter name == folder, description is valid YAML, 1..1024 chars and says when to use it ("Use"),
            SKILL.md <= 500 lines, every references/*.md is mentioned in its SKILL.md
  rules   : frontmatter keys, stack is a known stack, body <= 35 lines, names the skill(s) to load
  agents  : frontmatter name == file name, description present
  links   : every skill named in backticks after "skill"/"skills" exists; relative .md links resolve
Stdlib only.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from sync import ALL_STACKS  # noqa: E402

MAX_SKILL_LINES = 500
MAX_RULE_LINES = 35
RULE_KEYS = {"name", "stack", "scope", "globs", "description"}


def front(p: Path) -> tuple[dict[str, str], str] | None:
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", p.read_text(), re.S)
    if not m:
        return None
    meta = dict(line.split(": ", 1) for line in m.group(1).splitlines() if ": " in line)
    return {k.strip(): v.strip() for k, v in meta.items()}, m.group(2)


def yaml_unsafe(value: str) -> bool:
    """True if an unquoted frontmatter value is not a plain YAML string (`npx skills` then skips the skill)."""
    if value[:1] in {'"', "'"}:
        return False
    return ": " in value or " #" in value or value.endswith(":") or value[:1] in set("[]{}&*!|>%@`,#")


def main() -> int:
    errors: list[str] = []
    skills = {p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")}

    for name in sorted(skills):
        p = ROOT / "skills" / name / "SKILL.md"
        fm = front(p)
        if not fm:
            errors.append(f"{p}: no frontmatter")
            continue
        meta, body = fm
        if meta.get("name") != name:
            errors.append(f"{p}: name {meta.get('name')!r} != folder {name!r}")
        desc = meta.get("description", "")
        if yaml_unsafe(desc):
            errors.append(f"{p}: description is not a plain YAML string (no ': ' or ' #'); npx skills skips it")
        if not 1 <= len(desc) <= 1024:
            errors.append(f"{p}: description length {len(desc)} (1..1024)")
        if "Use " not in desc and "use " not in desc:
            errors.append(f"{p}: description must say when to use the skill ('Use when ...')")
        if (n := len(p.read_text().splitlines())) > MAX_SKILL_LINES:
            errors.append(f"{p}: {n} lines > {MAX_SKILL_LINES}; move detail to references/")
        for ref in sorted((p.parent / "references").glob("*.md")):
            if f"references/{ref.name}" not in body:
                errors.append(f"{ref}: not mentioned in {name}/SKILL.md (orphan reference)")

    for p in sorted((ROOT / "rules").glob("*.md")):
        fm = front(p)
        if not fm:
            errors.append(f"{p}: no frontmatter")
            continue
        meta, body = fm
        if missing := RULE_KEYS - meta.keys():
            errors.append(f"{p}: missing keys {sorted(missing)}")
        if meta.get("stack") not in ALL_STACKS:
            errors.append(f"{p}: unknown stack {meta.get('stack')!r}")
        if (n := len(body.strip().splitlines())) > MAX_RULE_LINES:
            errors.append(f"{p}: {n} body lines > {MAX_RULE_LINES}; rules stay short, detail goes in the skill")
        if not re.search(r"skills? `", body):
            errors.append(f"{p}: does not name the skill to load")

    for p in sorted((ROOT / "agents").glob("*.md")):
        fm = front(p)
        if not fm or fm[0].get("name") != p.stem or not fm[0].get("description"):
            errors.append(f"{p}: frontmatter needs name == {p.stem!r} and a description")

    docs = [
        ROOT / "AGENTS.md",
        ROOT / "README.md",
        *ROOT.glob("skills/**/*.md"),
        *ROOT.glob("rules/*.md"),
        *ROOT.glob("agents/*.md"),
    ]
    for p in docs:
        text = p.read_text()
        # "skill `x`", "skills `a` + `b`", "Load skills: `a` + `b` + ..." -> every backticked name must exist
        for m in re.finditer(r"\bskills?:?((?:\s*(?:`[a-z0-9-]+`|\+|,|and|or|the|\(|\))\s*)+)", text):
            for ref in re.findall(r"`([a-z0-9-]+)`", m.group(1)):
                if ref not in skills:
                    errors.append(f"{p.relative_to(ROOT)}: unknown skill `{ref}`")
        for link in re.findall(r"\]\(([^)#\s]+\.md)(?:#[^)]*)?\)", text):
            if not link.startswith("http") and not (p.parent / link).exists():
                errors.append(f"{p.relative_to(ROOT)}: broken link {link}")

    for e in errors:
        print(f"error: {e}")
    n_rules, n_agents = len(list((ROOT / "rules").glob("*.md"))), len(list((ROOT / "agents").glob("*.md")))
    print(f"checked {len(skills)} skills, {n_rules} rules, {n_agents} agents: {len(errors)} problems")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
