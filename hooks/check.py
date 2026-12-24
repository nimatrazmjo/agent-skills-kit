#!/usr/bin/env python3
"""agent-skills-kit post-edit check: lints the files an agent just changed and reports problems back.

Usage (from a hook): check.py --format claude|copilot|codex|antigravity  < event.json
       check.py --format claude --file path/to/file.ts   (testing)

Runs only linters the project already has (never installs anything):
  .ts .tsx .js .jsx .mjs .cjs  -> eslint (--max-warnings 0), prettier --check   from node_modules/.bin
  .py                          -> ruff check, ruff format --check               from .venv/bin or PATH
  .tf .tofu                    -> terraform/tofu fmt -check                     from PATH
Report only: never rewrites files (that would race the agent's own edits).
Type-check and tests are project-wide and slow: the agent runs them before saying "done".
Stdlib only, Python 3.9+.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

EDIT_TOOLS = {
    "edit",
    "write",
    "multiedit",
    "create",
    "str_replace",
    "str_replace_editor",
    "apply_patch",
    "write_file",
    "edit_file",
    "editfiles",
    "createfile",
    "replace_string_in_file",
}
PATH_KEYS = ("file_path", "filePath", "path", "Path", "target_file", "filename")
JS = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".mts", ".cts"}
TIMEOUT = 60
MAX_OUT = 4000


def edited_paths(p: dict[str, Any]) -> list[str]:
    name = str(p.get("tool_name") or p.get("toolName") or "").lower()
    args: Any = p.get("tool_input", p.get("toolArgs"))
    call = p.get("toolCall")
    if isinstance(call, dict):
        name, args = str(call.get("name", "")).lower(), call.get("args")
    if name not in EDIT_TOOLS:
        return []
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except ValueError:
            args = {"command": args}
    if not isinstance(args, dict):
        return []
    out = [str(args[k]) for k in PATH_KEYS if isinstance(args.get(k), str)]
    patch = args.get("command") or args.get("patch") or args.get("input")
    if isinstance(patch, str):  # Codex apply_patch envelope
        out += re.findall(r"^\*\*\* (?:Add File|Update File|Move to): (.+?)\s*$", patch, re.M)
    return list(dict.fromkeys(out))


def find_up(start: Path, name: str) -> Path | None:
    for d in (start, *start.parents):
        if (d / name).exists():
            return d
    return None


def node_bin(start: Path, tool: str) -> Path | None:
    for d in (start, *start.parents):
        b = d / "node_modules" / ".bin" / tool
        if b.exists():
            return b
    return None


def py_bin(start: Path, tool: str) -> str | None:
    for d in (start, *start.parents):
        for venv in (".venv", "venv"):
            b = d / venv / ("Scripts" if os.name == "nt" else "bin") / tool
            if b.exists():
                return str(b)
    return shutil.which(tool)


def run(cmd: list[str], cwd: Path) -> str | None:
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as e:
        return f"$ {' '.join(cmd)}\n{e}"
    if r.returncode == 0:
        return None
    return f"$ {' '.join(cmd)}\n{(r.stdout + r.stderr).strip()}"


def check_file(f: Path) -> list[str]:
    if not f.is_file() or "node_modules" in f.parts:
        return []
    problems: list[str | None] = []
    ext = f.suffix.lower()
    if ext in JS:
        proj = find_up(f.parent, "package.json") or f.parent
        eslint, prettier = node_bin(proj, "eslint"), node_bin(proj, "prettier")
        if eslint:
            problems.append(run([str(eslint), "--no-warn-ignored", "--max-warnings", "0", str(f)], proj))
        if prettier:
            problems.append(run([str(prettier), "--check", "--ignore-unknown", str(f)], proj))
    elif ext == ".py":
        proj = find_up(f.parent, "pyproject.toml") or f.parent
        ruff = py_bin(proj, "ruff")
        if ruff:
            problems.append(run([ruff, "check", "--quiet", str(f)], proj))
            problems.append(run([ruff, "format", "--check", "--quiet", str(f)], proj))
    elif ext in {".tf", ".tofu"}:
        tool = shutil.which("tofu" if ext == ".tofu" else "terraform") or shutil.which("tofu")
        if tool:
            problems.append(run([tool, "fmt", "-check", "-diff", str(f)], f.parent))
    return [p for p in problems if p]


def emit(fmt: str, report: str, payload: dict[str, Any]) -> int:
    msg = (
        "agent-skills-kit check: lint/format problems in the file you just edited. "
        "Fix them before continuing (do not disable the rule):\n" + report[:MAX_OUT]
    )
    if fmt in {"claude", "codex"}:
        print(msg, file=sys.stderr)  # exit 2 on PostToolUse: stderr is shown to the model
        return 2
    if fmt == "copilot":
        print(json.dumps({"additionalContext": msg}))
        return 0
    result = str(payload.get("result") or "")  # antigravity: append to the tool result
    print(json.dumps({"overwriteResult": (result + "\n\n" + msg).strip()}))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--format", choices=["claude", "copilot", "codex", "antigravity"], required=True)
    ap.add_argument("--file", action="append", help="check these files instead of reading a hook event")
    args = ap.parse_args(argv)
    payload: dict[str, Any] = {}
    if args.file:
        paths, cwd = args.file, Path.cwd()
    else:
        try:
            loaded = json.loads(sys.stdin.read() or "{}")
        except ValueError:
            return 0
        payload = loaded if isinstance(loaded, dict) else {}
        if args.format == "claude" and "toolName" in payload:
            return 0  # Copilot CLI: its own .github/hooks entry runs the check
        paths = edited_paths(payload)
        cwd = Path(str(payload.get("cwd") or os.getcwd()))
    problems: list[str] = []
    for raw in paths:
        f = Path(raw) if Path(raw).is_absolute() else cwd / raw
        problems += check_file(f.resolve())
    if problems:
        return emit(args.format, "\n\n".join(problems), payload)
    if args.format == "antigravity":
        print("{}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
