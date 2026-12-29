#!/usr/bin/env python3
"""Type-check and lint every TypeScript/Python code block in the skills.

Each block `<skill>.<n>` (n = index of that language's blocks in the file) needs a prelude in
tests/examples/preludes/ with its imports and stubs: <skill>.<n>.ts|tsx|py, plus an optional
<skill>.<n>.post.<ext> appended after the block. A block without a prelude fails the check, so
new examples cannot ship unchecked.

Usage: scripts/check_examples.py [--js] [--py]     (default: both)
  --js needs `pnpm install --frozen-lockfile` in tests/examples (tsc, ngc, eslint)
  --py runs ruff + mypy --strict through uv (dependency groups dev + examples in pyproject.toml)
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "tests" / "examples"
PRE = EX / "preludes"
JS_LANGS = {"ts": "ts", "typescript": "ts", "tsx": "tsx"}
PY_LANGS = {"python": "py", "py": "py"}


def blocks(langs: dict[str, str]) -> list[tuple[str, str, str]]:
    """(name, ext, code) for each block of the given languages, across all skill markdown."""
    out: list[tuple[str, str, str]] = []
    for md in sorted((ROOT / "skills").rglob("*.md")):
        skill = md.relative_to(ROOT / "skills").parts[0]
        stem = skill if md.name == "SKILL.md" else f"{skill}-{md.stem}"
        found = [
            (lang, code) for lang, code in re.findall(r"```(\w+)\n(.*?)```", md.read_text(), re.S) if lang in langs
        ]
        for i, (lang, code) in enumerate(found):
            out.append((f"{stem}.{i}", langs[lang], code))
    return out


def assemble(langs: dict[str, str], dest: Path) -> list[str]:
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    missing: list[str] = []
    for name, ext, code in blocks(langs):
        pre, post = PRE / f"{name}.{ext}", PRE / f"{name}.post.{ext}"
        if not pre.exists():
            missing.append(f"{name} (create {pre.relative_to(ROOT)})")
            continue
        body = (
            pre.read_text() + "\n// ---- skill block ----\n"
            if ext != "py"
            else pre.read_text() + "\n\n# ---- skill block ----\n"
        )
        body += code + ("\n" + post.read_text() if post.exists() else "")
        (dest / f"{name.replace('.', '_').replace('-', '_')}.{ext}").write_text(body)
    for shared in PRE.glob("_*"):
        if shared.suffix.lstrip(".") in langs.values():
            shutil.copy(shared, dest / shared.name)
    return missing


def run(cmd: list[str], cwd: Path) -> bool:
    print("$", " ".join(cmd), flush=True)
    return subprocess.run(cmd, cwd=cwd, check=False).returncode == 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--js", action="store_true")
    ap.add_argument("--py", action="store_true")
    a = ap.parse_args()
    do_js, do_py = (a.js or not a.py), (a.py or not a.js)
    ok, missing = True, []
    if do_js:
        missing += assemble(JS_LANGS, EX / "src")
        bin_ = EX / "node_modules" / ".bin"
        for cmd in (
            [str(bin_ / "tsc"), "-p", "tsconfig.json"],
            [str(bin_ / "tsc"), "-p", "tsconfig.nest.json"],
            [str(bin_ / "ngc"), "-p", "tsconfig.angular.json"],
            [str(bin_ / "eslint"), "--max-warnings", "0", "src"],
        ):
            ok = run(cmd, EX) and ok
    if do_py:
        missing += assemble(PY_LANGS, EX / "py")
        uv = ["uv", "run", "--locked", "--group", "examples", "--project", str(ROOT)]
        rules = "E,W,F,I,B,UP,SIM,C4,RUF,C90,ERA"
        ok = run([*uv, "ruff", "check", "--select", rules, "--ignore", "E501", "py"], EX) and ok
        ok = run([*uv, "mypy", "--strict", "py"], EX) and ok
    for m in missing:
        print(f"error: no prelude for block {m}")
    return 0 if ok and not missing else 1


if __name__ == "__main__":
    sys.exit(main())
