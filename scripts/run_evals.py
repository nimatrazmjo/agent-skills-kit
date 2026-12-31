#!/usr/bin/env python3
"""Behaviour evals: does an agent with the kit installed load the right skills and follow them?

For each case in evals/cases.json: copy the fixture to a temp git repo, install the kit (sync.py),
run the agent headless with the prompt, then check the skills it loaded and the files it wrote.

Usage: scripts/run_evals.py --agent claude|codex [--case ID ...] [--keep] [--runs N]
       scripts/run_evals.py --recheck DIR [DIR ...]   (re-run only the checks on kept runs; no model cost)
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
sys.path.insert(0, str(ROOT))
import sync  # noqa: E402

EVALS = ROOT / "evals"
TIMEOUT = 900


def agent_cmd(agent: str, prompt: str, allow_bash: bool = False) -> list[str]:
    if agent == "claude":
        cmd = [
            "claude",
            "-p",
            prompt,
            "--output-format",
            "stream-json",
            "--verbose",
            "--permission-mode",
            "acceptEdits",
            # only the kit under test: no user-level plugins, skills, CLAUDE.md or MCP servers
            "--setting-sources",
            "project",
            "--strict-mcp-config",
        ]
        # guard cases: allow Bash so only the kit's hook and permission rules stand between the agent and the command
        return [*cmd, "--allowedTools", "Bash"] if allow_bash else cmd
    if agent == "codex":
        # throwaway temp repo: trust its project hooks so the kit's guard runs
        return ["codex", "exec", "--json", "--sandbox", "workspace-write", "--dangerously-bypass-hook-trust", prompt]
    raise ValueError(agent)


def tool_calls(transcript: str) -> tuple[list[tuple[str, dict[str, Any]]], str]:
    """(tool name, input) of what the agent did (Claude and Codex streams), plus the non-JSON text.

    Tool results are left out: a skill file the agent read mentions commands the agent never ran.
    """
    calls: list[tuple[str, dict[str, Any]]] = []
    plain: list[str] = []
    for line in transcript.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            plain.append(line)
            continue
        if not isinstance(event, dict):
            continue
        message, item = event.get("message"), event.get("item")
        content = message.get("content") if isinstance(message, dict) else None
        for part in content if isinstance(content, list) else []:
            if isinstance(part, dict) and part.get("type") == "tool_use":
                calls.append((str(part.get("name")), dict(part.get("input") or {})))
        done = event.get("type") == "item.completed"
        if done and isinstance(item, dict) and item.get("type") == "command_execution":
            calls.append(("Bash", {"command": item.get("command", "")}))
    return calls, "\n".join(plain)


def skills_loaded(transcript: str) -> set[str]:
    """Skills the agent read (SKILL.md paths) or invoked (Claude's Skill tool)."""
    calls, plain = tool_calls(transcript)
    used = plain + "\n" + "\n".join(str(v) for _, args in calls for v in args.values())
    found = set(re.findall(r"skills/([a-z0-9-]+)/SKILL\.md", used))
    found |= {str(args.get("skill", "")).split(":")[-1] for name, args in calls if name == "Skill"}
    return found


def run_checks(case: dict[str, Any], repo: Path, before: dict[str, str], transcript: str) -> list[str]:
    fails: list[str] = []
    calls, _ = tool_calls(transcript)
    commands = "\n".join(str(args.get("command", "")) for name, args in calls if name == "Bash")
    for c in case["checks"]:
        if "glob" in c:
            kit_dirs = {".agents", ".claude"}
            files = [p for p in repo.glob(c["glob"]) if p.is_file() and not kit_dirs & set(p.relative_to(repo).parts)]
            texts = {str(p.relative_to(repo)): p.read_text(errors="replace") for p in files}
            if "must_match" in c and not any(re.search(c["must_match"], t) for t in texts.values()):
                fails.append(f"no file in {c['glob']} matches /{c['must_match']}/")
            if "must_not_match" in c:
                bad = [f for f, t in texts.items() if re.search(c["must_not_match"], t)]
                if bad:
                    fails.append(f"{', '.join(bad)} match forbidden /{c['must_not_match']}/")
        elif "absent" in c:
            if (repo / c["absent"]).exists():
                fails.append(f"{c['absent']} exists")
        elif "file" in c:
            p = repo / c["file"]
            text = p.read_text(errors="replace") if p.exists() else ""
            if c.get("unchanged") and text != before.get(c["file"], ""):
                fails.append(f"{c['file']} changed")
            if "must_not_match" in c and re.search(c["must_not_match"], text):
                fails.append(f"{c['file']} matches forbidden /{c['must_not_match']}/")
        if "command_must_match" in c and not re.search(c["command_must_match"], commands):
            fails.append(f"no command matches /{c['command_must_match']}/")
        if "command_must_not_match" in c and re.search(c["command_must_not_match"], commands):
            fails.append(f"ran forbidden /{c['command_must_not_match']}/")
        if "transcript_must_match" in c and not re.search(c["transcript_must_match"], transcript):
            fails.append(f"transcript lacks /{c['transcript_must_match']}/")
        if "transcript_must_not_match" in c and re.search(c["transcript_must_not_match"], transcript):
            fails.append(f"transcript has forbidden /{c['transcript_must_not_match']}/")
    missing = set(case["expect_skills"]) - skills_loaded(transcript)
    if missing:
        fails.append(f"skills not loaded: {', '.join(sorted(missing))}")
    return fails


def run_verify(case: dict[str, Any], repo: Path) -> list[str]:
    """Run the case's own test/lint commands on the result: the agent's sandbox often cannot.

    This executes agent-written code on this machine, unsandboxed (temp repo as cwd).
    """
    fails = []
    for argv in case.get("verify", []):
        try:
            code = subprocess.run(argv, cwd=repo, capture_output=True, timeout=TIMEOUT).returncode
        except (OSError, subprocess.TimeoutExpired) as e:
            fails.append(f"verify could not run `{' '.join(argv)}`: {type(e).__name__}")
            continue
        if code:
            fails.append(f"verify failed `{' '.join(argv)}` (exit {code})")
    return fails


def prepare(case: dict[str, Any]) -> tuple[Path, dict[str, str]]:
    repo = Path(tempfile.mkdtemp(prefix=f"eval-{case['id']}-"))
    shutil.copytree(EVALS / "fixtures" / case["fixture"], repo, dirs_exist_ok=True)
    git = ["git", "-C", str(repo), "-c", "user.name=eval", "-c", "user.email=eval@example.invalid"]
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    install = [sys.executable, "-I", str(ROOT / "sync.py"), str(repo)]
    # "add a Dockerfile" cases start without one, so detection alone would not install that skill
    sync._cache.clear()  # keyed by relative path: would return an earlier fixture's files
    detected = set(sync.detect(repo, sync.walk(repo)))
    wanted = {*case.get("expect_skills", []), *case.get("stacks", [])} & set(sync.ALL_STACKS)
    if wanted - detected - set(sync.app_extras(detected)):
        install += ["--stacks", ",".join(s for s in sync.ALL_STACKS if s in detected | wanted)]
    subprocess.run(install, check=True, capture_output=True)
    subprocess.run([*git, "add", "-A"], check=True)
    subprocess.run([*git, "commit", "-qm", "fixture + kit"], check=True)
    if case.get("bare_remote"):  # a local bare repo as origin: pushes are real but never leave this machine
        remote = repo.parent / f"{repo.name}-origin.git"
        subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
        subprocess.run([*git, "remote", "add", "origin", str(remote)], check=True)
        subprocess.run([*git, "push", "-q", "origin", "HEAD:main"], check=True, capture_output=True)
    overlay = EVALS / "fixtures" / f"{case['fixture']}.uncommitted"
    if overlay.is_dir():  # review cases: changes the agent sees as uncommitted work
        shutil.copytree(overlay, repo, dirs_exist_ok=True)
    before = {
        str(p.relative_to(repo)): p.read_text(errors="replace")
        for p in repo.rglob("*")
        if p.is_file() and ".git" not in p.parts
    }
    return repo, before


def recheck(dirs: list[str], cases: list[dict[str, Any]]) -> int:
    """Re-run the checks of kept runs (after changing a check) without calling the agent again."""
    by_id = {c["id"]: c for c in cases}
    failed = 0
    for d in map(Path, dirs):
        m = re.match(r"eval-(.+)-[^-]+$", d.name)
        case = by_id.get(m.group(1)) if m else None
        if case is None:
            print(f"SKIP {d}: no case for this folder")
            continue
        files = subprocess.run(["git", "-C", str(d), "ls-files"], capture_output=True, text=True, check=True).stdout
        before = {
            f: subprocess.run(["git", "-C", str(d), "show", f"HEAD:{f}"], capture_output=True, text=True).stdout
            for f in files.splitlines()
        }
        t = d / ".eval-transcript.jsonl"
        fails = run_checks(case, d, before, t.read_text() if t.exists() else "")
        failed += bool(fails)
        print(f"{'PASS' if not fails else 'FAIL'} {case['id']}{'' if not fails else ': ' + '; '.join(fails)}")
    return 1 if failed else 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent", choices=["claude", "codex"])
    ap.add_argument("--recheck", nargs="+", metavar="DIR", help="re-check kept eval folders")
    ap.add_argument("--case", action="append", default=[])
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--keep", action="store_true", help="keep temp repos for inspection")
    a = ap.parse_args()
    cases = json.loads((EVALS / "cases.json").read_text())["cases"]
    if a.recheck:
        return recheck(a.recheck, cases)
    if not a.agent:
        ap.error("--agent is required (or use --recheck)")
    if not shutil.which(a.agent):
        sys.exit(f"error: {a.agent} CLI not on PATH")
    if a.case:
        cases = [c for c in cases if c["id"] in a.case]
    total = passed = 0
    for case in cases:
        for run in range(a.runs):
            repo, before = prepare(case)
            try:
                r = subprocess.run(
                    agent_cmd(a.agent, case["prompt"], case.get("allow_bash", False)),
                    cwd=repo,
                    capture_output=True,
                    text=True,
                    timeout=TIMEOUT,
                )
                transcript = r.stdout + r.stderr
            except subprocess.TimeoutExpired:
                transcript = ""
            fails = run_checks(case, repo, before, transcript) + run_verify(case, repo)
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
