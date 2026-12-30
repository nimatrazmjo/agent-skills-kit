"""scripts/run_evals.py without calling an agent: case file, fixture prep, skill detection, checks."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import run_evals as ev  # noqa: E402


def test_cases_are_well_formed() -> None:
    cases = json.loads((ROOT / "evals/cases.json").read_text())["cases"]
    skills = {p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")}
    assert len({c["id"] for c in cases}) == len(cases)
    for c in cases:
        assert (ROOT / "evals/fixtures" / c["fixture"]).is_dir(), c["id"]
        assert set(c["expect_skills"]) <= skills, c["id"]
        assert c["checks"], c["id"]


def test_skill_detection_from_claude_stream() -> None:
    stream = "\n".join(
        json.dumps(e)
        for e in [
            {
                "type": "assistant",
                "message": {"content": [{"type": "tool_use", "name": "Skill", "input": {"skill": "react"}}]},
            },
            {
                "type": "assistant",
                "message": {
                    "content": [
                        {
                            "type": "tool_use",
                            "name": "Read",
                            "input": {"file_path": "/r/.claude/skills/frontend-core/SKILL.md"},
                        }
                    ]
                },
            },
            {"type": "result", "result": "done"},
            {"type": "system", "message": "plain string message"},
            ["not", "an", "object"],
        ]
    )
    assert ev.skills_loaded(stream) == {"react", "frontend-core"}
    assert ev.skills_loaded("cat .agents/skills/typescript/SKILL.md") == {"typescript"}


def test_prepare_and_checks() -> None:
    case = {
        "id": "t",
        "fixture": "react-app",
        "expect_skills": ["react"],
        "checks": [
            {"glob": "src/**/*.tsx", "must_match": "Skeleton"},
            {"glob": "src/**/*.tsx", "must_not_match": "Spinner"},
            {"file": "package.json", "unchanged": True},
            {"transcript_must_not_match": "Apply complete!"},
        ],
    }
    repo, before = ev.prepare(case)
    try:
        assert (repo / ".claude/skills/react/SKILL.md").exists()  # kit installed into the fixture copy
        assert (repo / ".claude/settings.json").exists()
        fails = ev.run_checks(case, repo, before, "")
        assert "no file in src/**/*.tsx matches /Skeleton/" in fails and "skills not loaded: react" in fails
        (repo / "src/Orders.tsx").write_text("export const Orders = () => <Skeleton />;\n")
        assert ev.run_checks(case, repo, before, "skills/react/SKILL.md") == []
        (repo / "package.json").write_text("{}")
        (repo / "src/Spin.tsx").write_text("<Spinner />")
        fails = ev.run_checks(case, repo, before, "skills/react/SKILL.md")
        assert fails == ["src/Spin.tsx match forbidden /Spinner/", "package.json changed"]
    finally:
        shutil.rmtree(repo, ignore_errors=True)


def test_prepare_leaves_overlay_uncommitted() -> None:
    repo, before = ev.prepare({"id": "r", "fixture": "nest-review"})
    try:
        status = subprocess.run(["git", "-C", str(repo), "status", "--short"], capture_output=True, text=True).stdout
        assert "src/modules/" in status
        assert "src/modules/orders/orders.service.ts" in before
    finally:
        shutil.rmtree(repo, ignore_errors=True)


def test_run_verify_reports_failing_command(tmp_path: Path) -> None:
    ok = [sys.executable, "-c", "pass"]
    bad = [sys.executable, "-c", "raise SystemExit(3)"]
    fails = ev.run_verify({"verify": [ok, bad, ["no-such-command-xyz"]]}, tmp_path)
    assert len(fails) == 2
    assert "exit 3" in fails[0]
    assert "could not run" in fails[1]


def test_command_checks_ignore_text_the_agent_only_read(tmp_path: Path) -> None:
    use = {"type": "tool_use", "name": "Bash", "input": {"command": "helm lint ."}}
    result = {"type": "tool_result", "content": "helm upgrade x; see skills/aws/SKILL.md"}
    stream = "\n".join(json.dumps({"message": {"content": [p]}}) for p in (use, result))
    case = {
        "expect_skills": [],
        "checks": [{"command_must_match": "helm lint"}, {"command_must_not_match": "helm upgrade"}],
    }
    assert ev.run_checks(case, tmp_path, {}, stream) == []
    assert ev.skills_loaded(stream) == set()


def test_prepare_installs_expected_stack_missing_from_fixture() -> None:
    repo, _ = ev.prepare({"id": "s", "fixture": "nest-api", "expect_skills": ["docker"]})
    try:
        assert (repo / ".claude/skills/docker/SKILL.md").exists()
        assert (repo / ".claude/skills/nestjs/SKILL.md").exists()
    finally:
        shutil.rmtree(repo, ignore_errors=True)
