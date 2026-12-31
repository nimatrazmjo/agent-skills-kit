"""End-to-end tests for sync.py on throwaway repos."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SYNC = ROOT / "sync.py"


def sync(dest: Path, *args: str) -> str:
    r = subprocess.run([sys.executable, "-I", str(SYNC), str(dest), *args], capture_output=True, text=True, check=False)
    assert r.returncode == 0, r.stderr
    return r.stdout


def snapshot(root: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for p in sorted(root.rglob("*")):
        if p.is_file() and ".git" not in p.relative_to(root).parts:
            out[str(p.relative_to(root))] = p.read_text(errors="replace")
    return out


def write(root: Path, rel: str, content: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content)


@pytest.fixture
def monorepo(tmp_path: Path) -> Path:
    write(tmp_path, "web/package.json", json.dumps({"dependencies": {"@angular/core": "22.3.4"}}))
    write(tmp_path, "web/angular.json", "{}")
    write(tmp_path, "api/package.json", json.dumps({"dependencies": {"@nestjs/core": "11.1.6"}}))
    write(
        tmp_path,
        "infra/main.tf",
        'terraform {\n  required_providers {\n    aws = { source = "hashicorp/aws" }\n  }\n}\n',
    )
    write(tmp_path, ".github/workflows/ci.yml", "on: push\njobs: {}\n")
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    return tmp_path


def test_detects_stacks_and_installs_all_tools(monorepo: Path) -> None:
    out = sync(monorepo)
    stacks = re.search(r"detected stacks: (.*)", out)
    assert stacks
    for s in ("angular", "nestjs", "terraform", "github-actions", "aws"):
        assert s in stacks.group(1).split(","), s
    for rel in (
        ".claude/skills/angular/SKILL.md",
        ".agents/skills/nestjs/SKILL.md",
        ".claude/agents/reviewer.md",
        ".github/agents/frontend-dev.agent.md",
        ".agents/agents/backend-dev.md",
        ".codex/agents/devops-dev.toml",
        ".claude/rules/angular.md",
        ".github/instructions/nestjs.instructions.md",
        ".agents/rules/terraform.md",
        "web/AGENTS.md",
        "api/AGENTS.md",
        "AGENTS.md",
        "CLAUDE.md",
        ".agents/hooks/guard.py",
        ".agents/hooks/check.py",
        ".claude/settings.json",
        ".github/hooks/agent-skills-kit.json",
        ".codex/hooks.json",
        ".codex/rules/agent-skills-kit.rules",
        ".agents/hooks.json",
        ".agents/agent-skills-kit.json",
    ):
        assert (monorepo / rel).is_file(), rel
    # Angular rule scoped to the Angular folder only
    assert "web/**" in (monorepo / ".claude/rules/angular.md").read_text()
    assert "api/**" not in (monorepo / ".claude/rules/angular.md").read_text()


def test_rerun_is_idempotent(monorepo: Path) -> None:
    sync(monorepo)
    first = snapshot(monorepo)
    sync(monorepo)
    assert snapshot(monorepo) == first


def test_agent_tool_limits(monorepo: Path) -> None:
    sync(monorepo)
    assert "tools: Read, Grep, Glob, Bash, Skill" in (monorepo / ".claude/agents/reviewer.md").read_text()
    assert 'tools: ["read", "search", "execute"]' in (monorepo / ".github/agents/reviewer.agent.md").read_text()
    ag = (monorepo / ".agents/agents/reviewer.md").read_text()
    assert "subagent: true" in ag and "edit_file" not in ag
    assert "tools:" not in (monorepo / ".claude/agents/backend-dev.md").read_text().split("---")[1]
    import tomllib

    agent = tomllib.loads((monorepo / ".codex/agents/reviewer.toml").read_text())
    assert agent["name"] == "reviewer" and agent["developer_instructions"].startswith("You are the reviewer")


def test_merges_existing_settings_and_hooks(monorepo: Path) -> None:
    user_hook = {"matcher": "Bash", "hooks": [{"type": "command", "command": "./my-hook.sh"}]}
    write(
        monorepo,
        ".claude/settings.json",
        json.dumps(
            {
                "model": "opus",
                "permissions": {"allow": ["Bash(pnpm test)"], "deny": ["Read(./.env)"]},
                "hooks": {"PreToolUse": [user_hook]},
            }
        ),
    )
    write(monorepo, ".agents/hooks.json", json.dumps({"mine": {"Stop": [{"type": "command", "command": "x"}]}}))
    sync(monorepo)
    cs = json.loads((monorepo / ".claude/settings.json").read_text())
    assert cs["model"] == "opus"
    assert cs["permissions"]["allow"] == ["Bash(pnpm test)"]
    assert cs["permissions"]["deny"][0] == "Read(./.env)" and "Bash(git push -f *)" in cs["permissions"]["deny"]
    assert "Bash(terraform apply *)" in cs["permissions"]["ask"]
    pre = cs["hooks"]["PreToolUse"]
    assert pre[0] == user_hook and "guard.py --format claude" in pre[1]["hooks"][0]["command"]
    assert "check.py --format claude" in cs["hooks"]["PostToolUse"][0]["hooks"][0]["command"]
    ag = json.loads((monorepo / ".agents/hooks.json").read_text())
    assert "mine" in ag and "agent-skills-kit" in ag

    # --no-hooks removes only what the kit added
    sync(monorepo, "--no-hooks")
    cs = json.loads((monorepo / ".claude/settings.json").read_text())
    assert cs == {
        "model": "opus",
        "permissions": {"allow": ["Bash(pnpm test)"], "deny": ["Read(./.env)"]},
        "hooks": {"PreToolUse": [user_hook]},
    }
    assert json.loads((monorepo / ".agents/hooks.json").read_text()) == {
        "mine": {"Stop": [{"type": "command", "command": "x"}]}
    }
    for rel in (
        ".agents/hooks/guard.py",
        ".github/hooks/agent-skills-kit.json",
        ".codex/hooks.json",
        ".codex/rules/agent-skills-kit.rules",
    ):
        assert not (monorepo / rel).exists(), rel


def test_installed_guard_runs_from_claude_hook_command(monorepo: Path) -> None:
    sync(monorepo)
    cs = json.loads((monorepo / ".claude/settings.json").read_text())
    cmd = cs["hooks"]["PreToolUse"][-1]["hooks"][0]["command"]
    event = {"tool_name": "Bash", "tool_input": {"command": "git push --force"}, "cwd": str(monorepo)}
    r = subprocess.run(
        cmd,
        shell=True,
        input=json.dumps(event),
        capture_output=True,
        text=True,
        env={**os.environ, "CLAUDE_PROJECT_DIR": str(monorepo)},
        check=False,
    )
    assert r.returncode == 2 and "force push" in r.stderr


def test_installed_guard_runs_from_codex_and_copilot_commands(monorepo: Path) -> None:
    sync(monorepo)
    event = json.dumps({"tool_name": "Bash", "tool_input": {"command": "git push -f"}})
    codex = json.loads((monorepo / ".codex/hooks.json").read_text())["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
    sub = monorepo / "api"
    r = subprocess.run(codex, shell=True, input=event, capture_output=True, text=True, cwd=sub, check=False)
    assert r.returncode == 2, r.stderr  # resolves the repo root from a subfolder
    cp = json.loads((monorepo / ".github/hooks/agent-skills-kit.json").read_text())["hooks"]["preToolUse"][0]
    r = subprocess.run(cp["bash"], shell=True, input=event, capture_output=True, text=True, cwd=monorepo, check=False)
    assert r.returncode == 2 and json.loads(r.stdout)["permissionDecision"] == "deny"


def test_manifest_records_version(monorepo: Path) -> None:
    import tomllib

    sync(monorepo)
    m = json.loads((monorepo / ".agents/agent-skills-kit.json").read_text())
    assert m["version"] == tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    assert "angular" in m["stacks"] and m["hooks"] is True


def test_stale_stack_is_removed(monorepo: Path) -> None:
    sync(monorepo)
    (monorepo / "infra/main.tf").unlink()
    out = sync(monorepo)
    assert "removed:" in out
    assert not (monorepo / ".claude/skills/terraform").exists()
    assert not (monorepo / ".claude/rules/terraform.md").exists()


def test_claude_guard_hook_blocks_on_failure(monorepo: Path) -> None:
    sync(monorepo)
    cs = json.loads((monorepo / ".claude/settings.json").read_text())
    assert cs["hooks"]["PreToolUse"][-1]["hooks"][0]["onFailure"] == "block"
    assert "Bash(terraform test *)" in cs["permissions"]["ask"]


def test_opentofu_installs_its_terraform_base(tmp_path: Path) -> None:
    write(tmp_path, "infra/main.tofu", "terraform {}\n")
    sync(tmp_path)
    for rel in (
        ".claude/skills/terraform/SKILL.md",
        ".claude/skills/opentofu/SKILL.md",
        ".claude/rules/terraform.md",
    ):
        assert (tmp_path / rel).is_file(), rel
    assert (tmp_path / ".claude/rules/opentofu.md").is_file()


def test_retired_code_review_skill_is_replaced(tmp_path: Path) -> None:
    old = (
        "---\nname: code-review\ndescription: Review a diff or a set of changes for correctness, security, "
        "contract match, and stack conventions.\n---\n"
    )
    write(tmp_path, ".claude/skills/code-review/SKILL.md", old)
    write(tmp_path, ".agents/skills/code-review/SKILL.md", "---\nname: code-review\n---\nmine\n")
    sync(tmp_path)
    assert not (tmp_path / ".claude/skills/code-review").exists()
    assert (tmp_path / ".agents/skills/code-review/SKILL.md").is_file()  # user's own skill stays
    assert (tmp_path / ".claude/skills/kit-review/SKILL.md").is_file()


def test_app_repo_gets_container_and_ci_skills_before_it_has_the_files(tmp_path: Path) -> None:
    write(tmp_path, "package.json", json.dumps({"dependencies": {"@nestjs/core": "12.0.0"}}))
    out = sync(tmp_path)
    assert "added for app repos: docker,docker-compose,github-actions" in out
    for skill in ("docker", "docker-compose", "github-actions", "devops-core"):
        assert (tmp_path / ".claude/skills" / skill / "SKILL.md").is_file(), skill
    assert (tmp_path / ".claude/rules/docker.md").is_file()


def test_app_repo_with_other_ci_gets_no_github_actions(tmp_path: Path) -> None:
    write(tmp_path, "package.json", json.dumps({"dependencies": {"react": "19.0.0"}}))
    write(tmp_path, ".gitlab-ci.yml", "stages: [test]\n")
    sync(tmp_path)
    assert (tmp_path / ".claude/skills/docker/SKILL.md").is_file()
    assert not (tmp_path / ".claude/skills/github-actions").exists()


def test_non_app_repo_and_explicit_stacks_get_no_extras(tmp_path: Path) -> None:
    write(tmp_path, "main.tf", "terraform {}\n")
    assert "added for app repos" not in sync(tmp_path)
    assert not (tmp_path / ".claude/skills/docker").exists()
    write(tmp_path, "package.json", json.dumps({"dependencies": {"react": "19.0.0"}}))
    sync(tmp_path, "--stacks", "react")
    assert not (tmp_path / ".claude/skills/docker").exists()
