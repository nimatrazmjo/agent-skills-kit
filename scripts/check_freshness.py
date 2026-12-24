#!/usr/bin/env python3
"""Compare the versions/support claims in scripts/facts.json with upstream; print a Markdown report.

Exit 1 when anything drifted (the weekly workflow then opens or updates one issue).
Sources: endoflife.date (eol:<product> latest in a cycle; eol-supported:<product> cycles not yet EOL),
npm registry, PyPI, GitHub releases (uses GH_TOKEN if set). Stdlib only.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import sys
import urllib.request
from pathlib import Path
from typing import Any

FACTS = Path(__file__).with_name("facts.json")


def get(url: str) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": "skills-freshness-check", "Accept": "application/json"})
    token = os.environ.get("GH_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def latest(fact: dict[str, Any]) -> Any:
    kind, _, name = fact["source"].partition(":")
    if kind == "eol":
        cycles = get(f"https://endoflife.date/api/{name}.json")
        return next(c["latest"] for c in cycles if str(c["cycle"]) == fact["cycle"])
    if kind == "eol-supported":
        today = dt.date.today().isoformat()
        cycles = get(f"https://endoflife.date/api/{name}.json")
        return sorted(
            (str(c["cycle"]) for c in cycles if c["eol"] is False or (isinstance(c["eol"], str) and c["eol"] > today)),
            key=lambda v: [int(x) for x in v.split(".")],
        )
    if kind == "npm":
        return get(f"https://registry.npmjs.org/{name}/latest")["version"]
    if kind == "pypi":
        return get(f"https://pypi.org/pypi/{name}/json")["info"]["version"]
    if kind == "github":
        return get(f"https://api.github.com/repos/{name}/releases/latest")["tag_name"]
    raise ValueError(f"unknown source {fact['source']}")


def main() -> int:
    facts = json.loads(FACTS.read_text())["facts"]
    rows, drift = [], 0
    for f in facts:
        try:
            now = latest(f)
        except Exception as e:  # report and keep going: one flaky source must not hide the rest
            rows.append(f"| {f['id']} | `{f['stated']}` | error: {e} | {', '.join(f['files'])} |")
            drift += 1
            continue
        if now != f["stated"]:
            drift += 1
            rows.append(f"| {f['id']} | `{f['stated']}` | `{now}` | {', '.join(f['files'])} |")
    if not drift:
        print(f"All {len(facts)} facts current.")
        return 0
    print(f"## Skill freshness: {drift} of {len(facts)} facts drifted\n")
    print("Update the skill text, re-run `scripts/check_examples.py`, then update `scripts/facts.json`.\n")
    print("| Fact | Skills say | Upstream now | Files |\n|---|---|---|---|")
    print("\n".join(rows))
    return 1


if __name__ == "__main__":
    sys.exit(main())
