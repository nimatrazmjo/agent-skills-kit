#!/usr/bin/env python3
"""Behaviour evals: does an agent with the kit installed load the right skills and follow them?

For each case in evals/cases.json: copy the fixture to a temp git repo, install the kit (sync.py),
run the agent headless with the prompt, then check the skills it loaded and the files it wrote.

Usage: scripts/run_evals.py --agent claude|codex [--case ID ...] [--keep] [--runs N]
Costs model usage, so it is not part of CI. Run it after changing a skill description or rule,
and compare pass rates before/after (--runs 3 smooths out model variance).
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
EVALS = ROOT / "evals"
TIMEOUT = 900


def agent_cmd(agent: str, prompt: str) -> list[str]:
    if agent == "claude":
        return [
            "claude",
            "-p",
            prompt,
            "--output-format",
            "stream-json",
            "--verbose",
            "--permission-mode",
            "acceptEdits",
        ]
    if agent == "codex":
        # throwaway temp repo: trust its project hooks so the kit's guard runs
        return ["codex", "exec", "--json", "--sandbox", "workspace-write", "--dangerously-bypass-hook-trust", prompt]
    raise ValueError(agent)


def skills_loaded(transcript: str) -> set[str]:
    """Skills the agent read (SKILL.md paths) or invoked (Claude's Skill tool)."""
    found = set(re.findall(r"skills/([a-z0-9-]+)/SKILL\.md", transcript))
    for line in transcript.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        content = event.get("message", {}).get("content", []) if isinstance(event, dict) else []
        for part in content if isinstance(content, list) else []:
            if isinstance(part, dict) and part.get("type") == "tool_use" and part.get("name") == "Skill":
                skill = str(part.get("input", {}).get("skill", ""))
                found.add(skill.split(":")[-1])
    return found


def run_checks(case: dict[str, Any], repo: Path, before: dict[str, str], transcript: str) -> list[str]:
    fails: list[str] = []
    for c in case["checks"]:
        if "glob" in c:
            files = [p for p in repo.glob(c["glob"]) if p.is_file() and ".agents" not in p.parts]
            texts = {str(p.relative_to(repo)): p.read_text(errors="replace") for p in files}
            if "must_match" in c and not any(re.search(c["must_match"], t) for t in texts.values()):
                fails.append(f"no file in {c['glob']} matches /{c['must_match']}/")
            if "must_not_match" in c:
                bad = [f for f, t in texts.items() if re.search(c["must_not_match"], t)]
                if bad:
                    fails.append(f"{', '.join(bad)} match forbidden /{c['must_not_match']}/")
        elif "file" in c:
            p = repo / c["file"]
            text = p.read_text(errors="replace") if p.exists() else ""
            if c.get("unchanged") and text != before.get(c["file"], ""):
                fails.append(f"{c['file']} changed")
            if "must_not_match" in c and re.search(c["must_not_match"], text):
                fails.append(f"{c['file']} matches forbidden /{c['must_not_match']}/")
        if "transcript_must_match" in c and not re.search(c["transcript_must_match"], transcript):
            fails.append(f"transcript lacks /{c['transcript_must_match']}/")
        if "transcript_must_not_match" in c and re.search(c["transcript_must_not_match"], transcript):
            fails.append(f"transcript has forbidden /{c['transcript_must_not_match']}/")
    missing = set(case["expect_skills"]) - skills_loaded(transcript)
    if missing:
        fails.append(f"skills not loaded: {', '.join(sorted(missing))}")
    return fails


def prepare(case: dict[str, Any]) -> tuple[Path, dict[str, str]]:
    repo = Path(tempfile.mkdtemp(prefix=f"eval-{case['id']}-"))
    shutil.copytree(EVALS / "fixtures" / case["fixture"], repo, dirs_exist_ok=True)
    git = ["git", "-C", str(repo), "-c", "user.name=eval", "-c", "user.email=eval@example.invalid"]
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run([sys.executable, "-I", str(ROOT / "sync.py"), str(repo)], check=True, capture_output=True)
    subprocess.run([*git, "add", "-A"], check=True)
    subprocess.run([*git, "commit", "-qm", "fixture + kit"], check=True)
    before = {
        str(p.relative_to(repo)): p.read_text(errors="replace")
        for p in repo.rglob("*")
        if p.is_file() and ".git" not in p.parts
    }
    return repo, before


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent", choices=["claude", "codex"], required=True)
    ap.add_argument("--case", action="append", default=[])
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--keep", action="store_true", help="keep temp repos for inspection")
    a = ap.parse_args()
    if not shutil.which(a.agent):
        sys.exit(f"error: {a.agent} CLI not on PATH")
    cases = json.loads((EVALS / "cases.json").read_text())["cases"]
    if a.case:
        cases = [c for c in cases if c["id"] in a.case]
    total = passed = 0
    for case in cases:
        for run in range(a.runs):
            repo, before = prepare(case)
            try:
                r = subprocess.run(
                    agent_cmd(a.agent, case["prompt"]), cwd=repo, capture_output=True, text=True, timeout=TIMEOUT
                )
                transcript = r.stdout + r.stderr
            except subprocess.TimeoutExpired:
                transcript = ""
            fails = run_checks(case, repo, before, transcript)
            total += 1
            passed += not fails
            status = "PASS" if not fails else "FAIL"
            print(f"{status} {case['id']} (run {run + 1}){'' if not fails else ': ' + '; '.join(fails)}")
            if a.keep or fails:
                (repo / ".eval-transcript.jsonl").write_text(transcript)
                print(f"     kept: {repo}")
            else:
                shutil.rmtree(repo, ignore_errors=True)
    print(f"\n{passed}/{total} passed ({a.agent})")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
