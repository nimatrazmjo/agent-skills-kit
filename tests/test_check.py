"""Tests for hooks/check.py: path extraction per tool and report formats (with a stub linter)."""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "hooks"))
import check  # noqa: E402

CHECK = ROOT / "hooks" / "check.py"


def test_edited_paths_per_tool() -> None:
    assert check.edited_paths({"tool_name": "Write", "tool_input": {"file_path": "/a/b.ts"}}) == ["/a/b.ts"]
    patch = "*** Begin Patch\n*** Update File: src/a.ts\n@@\n*** Add File: src/b.py\n+x\n*** End Patch"
    assert check.edited_paths({"tool_name": "apply_patch", "tool_input": {"command": patch}}) == [
        "src/a.ts",
        "src/b.py",
    ]
    assert check.edited_paths({"toolName": "edit", "toolArgs": json.dumps({"path": "x.ts"})}) == ["x.ts"]
    assert check.edited_paths({"toolCall": {"name": "edit_file", "args": {"Path": "/w/y.py"}}}) == ["/w/y.py"]
    assert check.edited_paths({"tool_name": "Bash", "tool_input": {"command": "echo"}}) == []


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """JS project whose stub eslint fails on files containing 'BAD'."""
    (tmp_path / "package.json").write_text("{}")
    bin_dir = tmp_path / "node_modules" / ".bin"
    bin_dir.mkdir(parents=True)
    eslint = bin_dir / "eslint"
    eslint.write_text('#!/bin/sh\nfor f; do :; done\nif grep -q BAD "$f"; then echo "$f: no-bad"; exit 1; fi\n')
    eslint.chmod(eslint.stat().st_mode | stat.S_IEXEC)
    return tmp_path


def _run(fmt: str, event: dict[str, object], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-I", str(CHECK), "--format", fmt],
        input=json.dumps(event),
        capture_output=True,
        text=True,
        cwd=cwd,
        check=False,
        env={**os.environ},
    )


@pytest.mark.skipif(os.name == "nt", reason="stub linter is a shell script")
def test_formats(project: Path) -> None:
    good, bad = project / "good.ts", project / "bad.ts"
    good.write_text("export const a = 1;\n")
    bad.write_text("BAD\n")

    ok = _run("claude", {"tool_name": "Write", "tool_input": {"file_path": str(good)}}, project)
    assert ok.returncode == 0 and ok.stderr == ""

    claude = _run("claude", {"tool_name": "Edit", "tool_input": {"file_path": str(bad)}}, project)
    assert claude.returncode == 2 and "no-bad" in claude.stderr

    codex = _run(
        "codex",
        {"tool_name": "apply_patch", "tool_input": {"command": "*** Update File: bad.ts"}, "cwd": str(project)},
        project,
    )
    assert codex.returncode == 2 and "no-bad" in codex.stderr

    copilot = _run("copilot", {"toolName": "edit", "toolArgs": {"path": str(bad)}}, project)
    assert copilot.returncode == 0 and "no-bad" in json.loads(copilot.stdout)["additionalContext"]

    ag = _run(
        "antigravity", {"toolCall": {"name": "write_file", "args": {"Path": str(bad)}}, "result": "written"}, project
    )
    out = json.loads(ag.stdout)["overwriteResult"]
    assert out.startswith("written") and "no-bad" in out
    assert (
        json.loads(
            _run("antigravity", {"toolCall": {"name": "write_file", "args": {"Path": str(good)}}}, project).stdout
        )
        == {}
    )


def test_no_linter_installed_is_silent(tmp_path: Path) -> None:
    f = tmp_path / "a.ts"
    f.write_text("BAD\n")
    r = _run("claude", {"tool_name": "Write", "tool_input": {"file_path": str(f)}}, tmp_path)
    assert r.returncode == 0 and r.stderr == ""
