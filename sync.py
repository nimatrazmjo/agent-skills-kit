#!/usr/bin/env python3
"""Install agent-skills-kit into a project for Claude Code, GitHub Copilot, Codex and Antigravity.

Usage: sync.py <project-dir> [--stacks a,b,...] [--all] [--link] [--dry-run]

Default: auto-detect stacks and the folders they live in.
Writes:
  .agents/skills/<skill>/               Codex, Antigravity, Copilot
  .claude/skills/<skill>/               Claude Code
  .claude/agents/<agent>.md             Claude Code subagents
  .github/agents/<agent>.agent.md       Copilot custom agents
  .claude/rules/<rule>.md               Claude Code path-scoped rules   (paths:)
  .github/instructions/<rule>.instructions.md  Copilot path rules      (applyTo:)
  .agents/rules/<rule>.md               Antigravity rules               (trigger: glob)
  <dir>/AGENTS.md managed rules block   Codex (nested AGENTS.md per folder)
  AGENTS.md managed global block, CLAUDE.md "@AGENTS.md" import
  .agents/agents/<agent>.md             Antigravity subagents
  .codex/agents/<agent>.toml            Codex custom agents
Guardrails (skip with --no-hooks):
  .agents/hooks/{guard,check}.py        pre-command guard + post-edit lint (shared by all tools)
  .claude/settings.json                 Claude hooks + permissions (merged, other keys kept)
  .github/hooks/agent-skills-kit.json   Copilot hooks
  .codex/hooks.json, .codex/rules/agent-skills-kit.rules   Codex hooks (merged) + prompt rules
  .agents/hooks.json                    Antigravity hooks (merged, key "agent-skills-kit")
  .agents/agent-skills-kit.json         install manifest (kit version, stacks)
Kit-owned skills/agents/rules no longer selected are removed; other files are not touched.
Stdlib only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any

SRC = Path(__file__).resolve().parent
KIT = "agent-skills-kit"
VERSION = tomllib.loads((SRC / "pyproject.toml").read_text())["project"]["version"]

CORE_SKILLS = [
    "orchestrator",
    "api-contract",
    "kit-review",
    "project-structure",
    "dev-workflow",
    "debugging",
    "testing",
]
# renamed or removed skills: old name -> text that identifies the kit's own copy (a user's skill stays)
RETIRED_SKILLS = {
    "code-review": "description: Review a diff or a set of changes for correctness, security, contract match",
}
LANG_STACKS = ["typescript", "python"]
FE_STACKS = ["angular", "react"]
BE_STACKS = ["nestjs", "fastapi", "django"]
OPS_STACKS = [
    "docker",
    "docker-compose",
    "kubernetes",
    "helm",
    "terraform",
    "opentofu",
    "ansible",
    "github-actions",
    "gitlab-ci",
    "azure-pipelines",
    "argocd",
    "aws",
    "azure",
    "gcp",
    "observability",
]
ALL_STACKS = LANG_STACKS + FE_STACKS + BE_STACKS + OPS_STACKS
TS_FRAMEWORKS = {"angular", "react", "nestjs"}
PY_FRAMEWORKS = {"fastapi", "django"}

PRUNE_DIRS = {
    "node_modules",
    ".git",
    ".venv",
    "venv",
    ".terraform",
    ".agents",
    ".claude",
    ".codex",
    "dist",
    "build",
    ".next",
    ".angular",
    "__pycache__",
    ".mypy_cache",
    ".ruff_cache",
    ".pytest_cache",
    "coverage",
}
PROJECT_MARKERS = {
    "package.json",
    "pyproject.toml",
    "uv.lock",
    "setup.py",
    "requirements.txt",
    "Chart.yaml",
    "ansible.cfg",
}
MAX_DEPTH = 6
MAX_READ = 512 * 1024

# ---------------------------------------------------------------- files ----


def walk(root: Path) -> list[PurePosixPath]:
    out: list[PurePosixPath] = []
    for dirpath, dirnames, filenames in os.walk(root):
        rel = Path(dirpath).relative_to(root)
        depth = 0 if str(rel) == "." else len(rel.parts)
        dirnames[:] = [d for d in dirnames if d not in PRUNE_DIRS and depth < MAX_DEPTH]
        for f in filenames:
            out.append(PurePosixPath(*rel.parts, f) if str(rel) != "." else PurePosixPath(f))
    return out


_cache: dict[PurePosixPath, str] = {}


def text(root: Path, rel: PurePosixPath) -> str:
    if rel not in _cache:
        try:
            p = root / rel
            _cache[rel] = "" if p.stat().st_size > MAX_READ else p.read_text(errors="ignore")
        except OSError:
            _cache[rel] = ""
    return _cache[rel]


# ------------------------------------------------------------- detection ---


def detect(root: Path, files: list[PurePosixPath]) -> dict[str, list[PurePosixPath]]:
    """Return stack -> evidence files (paths relative to root)."""

    def s(f: PurePosixPath) -> str:
        return "/" + str(f)  # leading slash so patterns can anchor on '/'

    def by_name(rx: str) -> list[PurePosixPath]:
        r = re.compile(rx)
        return [f for f in files if r.search(s(f))]

    def by_text(name_rx: str, text_rx: str) -> list[PurePosixPath]:
        t = re.compile(text_rx, re.M)
        return [f for f in by_name(name_rx) if t.search(text(root, f))]

    pkg = r"/package\.json$"
    py = r"/(pyproject\.toml|requirements[^/]*\.txt|Pipfile)$"
    yml, tf = r"\.ya?ml$", r"\.(tf|tofu)$"
    ev: dict[str, list[PurePosixPath]] = {}

    def add(stack: str, found: list[PurePosixPath]) -> None:
        if found:
            ev.setdefault(stack, []).extend(found)

    add("angular", by_text(pkg, r'"@angular/core"'))
    add("react", by_text(pkg, r'"react"\s*:'))
    add("nestjs", by_text(pkg, r'"@nestjs/core"'))
    add("fastapi", by_text(py, r"(^|[^a-z])fastapi"))
    add("django", by_text(py, r"(^|[^a-z])[Dd]jango"))
    add("typescript", by_name(r"/tsconfig[^/]*\.json$"))
    add("python", by_name(r"/(pyproject\.toml|uv\.lock|setup\.py)$"))
    add("docker", by_name(r"/(Dockerfile|Containerfile)[^/]*$|\.Dockerfile$"))
    add("docker-compose", by_name(r"/(docker-)?compose(\.[A-Za-z0-9_-]+)?\.ya?ml$"))
    add("helm", by_name(r"/Chart\.yaml$"))
    k8s = by_name(r"/kustomization\.ya?ml$") + [
        f
        for f in by_text(yml, r"^kind: *(Deployment|StatefulSet|DaemonSet|CronJob|Ingress)\s*$")
        if "/templates/" not in s(f)
    ]  # helm templates are covered by helm
    add("kubernetes", k8s)
    tofu = by_name(r"\.tofu$") + by_text(r"/\.terraform\.lock\.hcl$", r"registry\.opentofu\.org")
    if tofu:
        add("opentofu", tofu + by_name(r"\.tf$"))
    else:
        add("terraform", by_name(r"\.tf$"))
    add("ansible", by_name(r"/ansible\.cfg$|/roles/[^/]+/tasks/main\.ya?ml$") + by_text(yml, r"ansible\.builtin\."))
    add("github-actions", by_name(r"^/\.github/workflows/[^/]+\.ya?ml$"))
    add("gitlab-ci", by_name(r"^/\.gitlab-ci\.ya?ml$"))
    add("azure-pipelines", by_name(r"/(azure-pipelines[^/]*\.ya?ml)$|^/\.azure-pipelines/|^/\.azuredevops/.*\.ya?ml$"))
    add("argocd", by_text(yml, r"apiVersion: *argoproj\.io/"))
    add("aws", by_text(tf, r'hashicorp/aws|provider +"aws"') + by_name(r"/(cdk\.json|samconfig\.toml)$"))
    add("azure", by_text(tf, r'hashicorp/azurerm|azure/azapi|provider +"azurerm"') + by_name(r"\.bicep$"))
    add("gcp", by_text(tf, r'hashicorp/google|provider +"google"') + by_name(r"/cloudbuild\.ya?ml$"))
    add(
        "observability",
        by_text(f"{pkg}|{py}", r"opentelemetry") + by_name(r"/(prometheus|otel[^/]*|otelcol[^/]*)\.ya?ml$"),
    )

    # framework implies language, evidence = framework manifests
    for fw in TS_FRAMEWORKS & ev.keys():
        ev.setdefault("typescript", []).extend(ev[fw])
    for fw in PY_FRAMEWORKS & ev.keys():
        ev.setdefault("python", []).extend(ev[fw])
    return ev


def app_extras(stacks: set[str]) -> list[str]:
    """Stacks an app repo gets before it has the files: "add a Dockerfile" must find the skill."""
    if not stacks & {*FE_STACKS, *BE_STACKS}:
        return []
    ci = [] if stacks & {"gitlab-ci", "azure-pipelines"} else ["github-actions"]  # never a second CI system
    return [s for s in ["docker", "docker-compose", *ci] if s not in stacks]


def project_root(root: Path, f: PurePosixPath) -> PurePosixPath:
    """Nearest ancestor dir of f holding a project marker; else f's own dir (e.g. infra/ for *.tf)."""
    d = f.parent
    while str(d) not in ("", "."):
        if any((root / d / m).exists() for m in PROJECT_MARKERS):
            return d
        d = d.parent
    if f.parts and f.parts[0].startswith("."):  # .github/, .gitlab/, .azuredevops/ -> repo root
        return PurePosixPath(".")
    return f.parent


def collapse(dirs: set[PurePosixPath]) -> list[PurePosixPath]:
    """Drop dirs that are inside another dir in the set."""
    if PurePosixPath(".") in dirs:
        return [PurePosixPath(".")]
    keep = [d for d in dirs if not any(o != d and o in d.parents for o in dirs)]
    return sorted(keep, key=str)


# ----------------------------------------------------------------- rules ---


@dataclass
class Rule:
    name: str
    stack: str
    scope: str  # file | project | evidence
    globs: list[str]
    description: str
    body: str


def load_rules() -> dict[str, Rule]:
    rules: dict[str, Rule] = {}
    for p in sorted((SRC / "rules").glob("*.md")):
        raw = p.read_text()
        m = re.match(r"^---\n(.*?)\n---\n\n?(.*)$", raw, re.S)
        if not m:
            sys.exit(f"error: bad frontmatter in {p}")
        meta = dict(line.split(": ", 1) for line in m.group(1).splitlines() if ": " in line)
        rules[meta["name"]] = Rule(
            meta["name"],
            meta["stack"],
            meta["scope"],
            [g.strip() for g in meta["globs"].split(",") if g.strip()],
            meta["description"],
            m.group(2),
        )
    return rules


def scope_dirs(root: Path, rule: Rule, evidence: list[PurePosixPath]) -> list[PurePosixPath]:
    if not evidence:
        return [PurePosixPath(".")]
    if rule.scope == "evidence":
        return collapse({f.parent if str(f.parent) != "" else PurePosixPath(".") for f in evidence})
    return collapse({project_root(root, f) for f in evidence})


def prefixed(rule: Rule, dirs: list[PurePosixPath]) -> list[str]:
    if rule.scope == "file" or dirs == [PurePosixPath(".")]:
        return rule.globs
    out: list[str] = []
    for d in dirs:
        for g in rule.globs:
            out.append(f"{d}/{g}")
    return out


def render(fmt: str, rule: Rule, globs: list[str]) -> str:
    header = f"<!-- generated by {KIT} from rules/{rule.name}.md; edit the source, not this file -->\n"
    if fmt == "claude":
        paths = "\n".join(f'  - "{g}"' for g in globs)
        return f"---\npaths:\n{paths}\n---\n{header}\n{rule.body}"
    if fmt == "copilot":
        return f'---\napplyTo: "{",".join(globs)}"\n---\n{header}\n{rule.body}'
    if fmt == "antigravity":
        return (
            f'---\ntrigger: glob\ndescription: "{rule.description}"\nglobs: "{", ".join(globs)}"\n---\n'
            f"{header}\n{rule.body}"
        )
    raise ValueError(fmt)


RULE_TARGETS = {
    "claude": (".claude/rules", "{}.md"),
    "copilot": (".github/instructions", "{}.instructions.md"),
    "antigravity": (".agents/rules", "{}.md"),
}

# ------------------------------------------------------------------- io ----


class IO:
    def __init__(self, dest: Path, dry: bool, link: bool) -> None:
        self.dest, self.dry, self.link = dest, dry, link

    def _log(self, msg: str) -> None:
        print(f"[dry-run] {msg}")

    def rm(self, p: Path) -> None:
        if not (p.exists() or p.is_symlink()):
            return
        if self.dry:
            return self._log(f"rm {p}")
        if p.is_dir() and not p.is_symlink():
            shutil.rmtree(p)
        else:
            p.unlink()

    def copy_dir(self, src: Path, dst: Path) -> None:
        self.rm(dst)
        if self.dry:
            return self._log(f"{'link' if self.link else 'copy'} {src} -> {dst}")
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.symlink_to(src) if self.link else shutil.copytree(src, dst)

    def copy_file(self, src: Path, dst: Path) -> None:
        self.rm(dst)
        if self.dry:
            return self._log(f"{'link' if self.link else 'copy'} {src} -> {dst}")
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.symlink_to(src) if self.link else shutil.copy2(src, dst)

    def write(self, dst: Path, content: str) -> None:
        if self.dry:
            return self._log(f"write {dst}")
        dst.parent.mkdir(parents=True, exist_ok=True)
        if dst.is_symlink():
            dst.unlink()
        dst.write_text(content)


def set_block(io: IO, path: Path, tag: str, content: str | None, new_file_tail: str = "") -> None:
    """Insert/replace/remove a managed block <!-- KIT:tag:start --> ... <!-- KIT:tag:end -->."""
    start, end = f"<!-- {KIT}:{tag}:start -->", f"<!-- {KIT}:{tag}:end -->"
    block = f"{start}\n{content.rstrip()}\n{end}" if content is not None else ""
    old = path.read_text() if path.exists() else None
    if old is not None and start in old and end in old:
        pre, rest = old.split(start, 1)
        _, post = rest.split(end, 1)
        new = (pre + block + post) if block else (pre.rstrip("\n") + "\n" + post.lstrip("\n"))
        if not new.strip():
            io.rm(path)
            return
    elif block:
        new = (old.rstrip("\n") + "\n\n" + block + "\n") if old else (block + "\n" + new_file_tail)
    else:
        return
    if new != old:
        io.write(path, new)


# ----------------------------------------------------------- guardrails ----

HOOK_DIR = ".agents/hooks"
OWN_HOOK = re.compile(r"\.agents/hooks/(guard|check)\.py")  # marks kit-installed hook commands
GIT_ROOT = '"$(git rev-parse --show-toplevel)"'

# Claude permission rules: a backstop for Claude Code versions that ignore the hook's onFailure.
CLAUDE_PERMISSIONS = {
    "deny": [
        "Bash(git push --force *)",
        "Bash(git push -f *)",
        "Bash(git commit --no-verify *)",
        "Bash(git push --no-verify *)",
    ],
    "ask": [
        f"Bash({t} {v} *)"
        for t, vs in {
            "terraform": ["apply", "destroy", "import", "test", "refresh", "state rm", "state mv"],
            "tofu": ["apply", "destroy", "import", "test", "refresh", "state rm", "state mv"],
            "alembic": ["upgrade", "downgrade"],
            "aws": ["secretsmanager get-secret-value"],
            "az": ["keyvault secret show"],
            "gcloud": ["secrets versions access"],
            "kubectl": ["apply", "create", "delete", "edit", "patch", "replace", "scale", "drain"],
            "helm": ["install", "upgrade", "uninstall", "rollback"],
            "docker": ["push"],
            "argocd": ["app sync", "app delete"],
        }.items()
        for v in vs
    ]
    + ["Bash(ansible-playbook *)", "Bash(ansible-pull *)", "Bash(ansible *)"],
}

# Tool limits per agent. Codex custom agents cannot be limited (they inherit the parent's sandbox).
AGENT_TOOLS: dict[str, dict[str, str]] = {
    "reviewer": {
        "claude": "tools: Read, Grep, Glob, Bash, Skill",
        "copilot": 'tools: ["read", "search", "execute"]',
        "antigravity": "tools: [read_file, run_command, send_message]",
    },
}
ANTIGRAVITY_DEV_TOOLS = "tools: [read_file, edit_file, write_file, run_command, send_message]"


def is_retired_skill(path: Path, marker: str) -> bool:
    if path.is_symlink():
        return Path(os.readlink(path)).parent == SRC / "skills"
    skill = path / "SKILL.md"
    return skill.is_file() and marker in skill.read_text(errors="ignore")


def hook_cmd(script: str, fmt: str, root: str) -> str:
    return f"python3 {root}/{HOOK_DIR}/{script}.py --format {fmt}"


def read_json(path: Path) -> dict[str, object]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text())
    except ValueError:
        sys.exit(f"error: {path} is not valid JSON; fix it or remove it, then re-run")
    return data if isinstance(data, dict) else {}


def as_dict(x: object) -> dict[str, Any]:
    return x if isinstance(x, dict) else {}


def write_json(io: IO, path: Path, data: dict[str, object]) -> None:
    if not data:
        io.rm(path)
        return
    new = json.dumps(data, indent=2) + "\n"
    if not path.exists() or path.read_text() != new:
        io.write(path, new)


def merge_event_hooks(hooks: dict[str, object], wanted: dict[str, list[dict[str, object]]]) -> dict[str, object]:
    """Claude/Codex shape {Event: [{matcher, hooks: [...]}]}: drop kit groups, append the wanted ones."""
    out: dict[str, object] = {}
    for event, groups in hooks.items():
        kept = [
            g
            for g in (groups if isinstance(groups, list) else [])
            if not (isinstance(g, dict) and OWN_HOOK.search(json.dumps(g.get("hooks", []))))
        ]
        if kept:
            out[event] = kept
    for event, groups in wanted.items():
        prior = out.get(event)
        out[event] = [*(prior if isinstance(prior, list) else []), *groups]
    return out


def event_groups(fmt: str, root: str, pre: str, post: str) -> dict[str, list[dict[str, object]]]:
    guard: dict[str, object] = {"type": "command", "command": hook_cmd("guard", fmt, root), "timeout": 10}
    if fmt == "claude":
        guard["onFailure"] = "block"  # crash, timeout or missing python3 must not let the command run
    return {
        "PreToolUse": [{"matcher": pre, "hooks": [guard]}],
        "PostToolUse": [
            {"matcher": post, "hooks": [{"type": "command", "command": hook_cmd("check", fmt, root), "timeout": 120}]}
        ],
    }


def install_guardrails(io: IO, dest: Path, on: bool, old_manifest: dict[str, object]) -> None:
    for script in ("guard", "check"):
        dst = dest / HOOK_DIR / f"{script}.py"
        if on:
            io.copy_file(SRC / "hooks" / f"{script}.py", dst)
        else:
            io.rm(dst)

    # Claude Code: hooks + permissions merged into the shared project settings
    path = dest / ".claude/settings.json"
    cs = read_json(path)
    wanted = event_groups("claude", '"$CLAUDE_PROJECT_DIR"', "Bash", "Edit|Write|MultiEdit") if on else {}
    hooks = merge_event_hooks(as_dict(cs.get("hooks")), wanted)
    if hooks:
        cs["hooks"] = hooks
    else:
        cs.pop("hooks", None)
    prev = old_manifest.get("claude_permissions") or {}
    perms = as_dict(cs.get("permissions"))
    for kind in ("deny", "ask"):
        old = set(prev.get(kind, [])) if isinstance(prev, dict) else set()
        rules = [r for r in perms.get(kind, []) if r not in old and r not in CLAUDE_PERMISSIONS[kind]]
        rules += CLAUDE_PERMISSIONS[kind] if on else []
        if rules:
            perms[kind] = rules
        else:
            perms.pop(kind, None)
    if perms:
        cs["permissions"] = perms
    else:
        cs.pop("permissions", None)
    write_json(io, path, cs)

    # GitHub Copilot (CLI, cloud agent, VS Code): kit-owned file; cwd is the repo root
    cp: dict[str, object] = {}
    if on:
        cp = {
            "version": 1,
            "hooks": {
                event: [
                    {
                        "type": "command",
                        "bash": hook_cmd(script, "copilot", "."),
                        "powershell": hook_cmd(script, "copilot", ".").replace("python3", "python"),
                        "cwd": ".",
                        "timeoutSec": timeout,
                    }
                ]
                for event, script, timeout in (("preToolUse", "guard", 10), ("postToolUse", "check", 120))
            },
        }
    write_json(io, dest / ".github/hooks/agent-skills-kit.json", cp)

    # Codex: hooks.json merged (trusted projects only) + prompt/forbidden rules
    path = dest / ".codex/hooks.json"
    cx = read_json(path)
    hooks = merge_event_hooks(
        as_dict(cx.get("hooks")), event_groups("codex", GIT_ROOT, "Bash", "Edit|Write") if on else {}
    )
    if hooks:
        cx["hooks"] = hooks
    else:
        cx.pop("hooks", None)
    write_json(io, path, cx)
    rules_file = dest / ".codex/rules/agent-skills-kit.rules"
    if on:
        io.copy_file(SRC / "hooks/codex.rules", rules_file)
    else:
        io.rm(rules_file)

    # Antigravity: named entry in the workspace hooks.json (user/workspace hooks fail open)
    path = dest / ".agents/hooks.json"
    ag = read_json(path)
    ag.pop(KIT, None)
    if on:
        ag[KIT] = event_groups("antigravity", GIT_ROOT, "run_command", "write_file|edit_file")
    write_json(io, path, ag)


def agent_variants(src: Path) -> dict[str, tuple[Path, str]]:
    """Per-tool agent files from one source agent (frontmatter: name, description; body: prompt)."""
    n = src.stem
    raw = src.read_text()
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", raw, re.S)
    if not m:
        sys.exit(f"error: {src} has no frontmatter")
    front, body = m.group(1), m.group(2).lstrip("\n")
    meta = dict(line.split(": ", 1) for line in front.splitlines() if ": " in line)
    tools = AGENT_TOOLS.get(n, {})

    def md(*extra: str) -> str:
        lines = [front, *[e for e in extra if e]]
        return "---\n" + "\n".join(lines) + "\n---\n\n" + body

    if "'''" in body:
        sys.exit(f"error: {src} body contains triple quotes (breaks the Codex TOML)")
    toml = (
        f"name = {json.dumps(meta['name'])}\n"
        f"description = {json.dumps(meta['description'])}\n"
        f"developer_instructions = '''\n{body.rstrip()}\n'''\n"
    )
    return {
        "claude": (Path(".claude/agents") / f"{n}.md", md(tools.get("claude", ""))),
        "copilot": (Path(".github/agents") / f"{n}.agent.md", md(tools.get("copilot", ""))),
        "antigravity": (
            Path(".agents/agents") / f"{n}.md",
            md("subagent: true", tools.get("antigravity", ANTIGRAVITY_DEV_TOOLS)),
        ),
        "codex": (Path(".codex/agents") / f"{n}.toml", toml),
    }


# ----------------------------------------------------------------- main ----


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dest")
    ap.add_argument("--stacks", default="")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--link", action="store_true", help="symlink instead of copy (local use only)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-hooks", action="store_true", help="do not install guardrail hooks (removes kit hooks)")
    a = ap.parse_args()

    dest = Path(a.dest).resolve()
    if not dest.is_dir():
        sys.exit(f"error: {a.dest} is not a directory")
    io = IO(dest, a.dry_run, a.link)

    files = walk(dest)
    evidence = detect(dest, files)

    if a.all:
        stacks = list(ALL_STACKS)
    elif a.stacks:
        stacks = [s.strip() for s in a.stacks.split(",") if s.strip()]
        bad = [s for s in stacks if s not in ALL_STACKS]
        if bad:
            sys.exit(f"error: unknown stack {bad} (valid: {' '.join(ALL_STACKS)})")
    else:
        stacks = [s for s in ALL_STACKS if s in evidence]
        print(f"detected stacks: {','.join(stacks) or 'none'}")
        extras = app_extras(set(stacks))
        if extras:
            stacks += extras
            print(f"added for app repos: {','.join(extras)} (--stacks sets an exact list)")

    st = set(stacks)
    if st & TS_FRAMEWORKS:
        st.add("typescript")
    if st & PY_FRAMEWORKS:
        st.add("python")
    if "opentofu" in st:  # the opentofu skill and rule only list differences from terraform
        st.add("terraform")
        evidence.setdefault("terraform", list(evidence.get("opentofu", [])))
    has_fe, has_be, has_ops = bool(st & set(FE_STACKS)), bool(st & set(BE_STACKS)), bool(st & set(OPS_STACKS))

    skills = CORE_SKILLS + [s for s in ALL_STACKS if s in st]
    skills += (
        (["frontend-core"] if has_fe else [])
        + (["backend-core", "database"] if has_be else [])
        + (["devops-core", "devsecops", "renovate"] if has_ops else [])
    )

    # skills
    kit_skills = [p.name for p in (SRC / "skills").iterdir() if p.is_dir()]
    removed: list[str] = []
    for target in (".agents/skills", ".claude/skills"):
        for sk in kit_skills:
            dst = dest / target / sk
            if sk in skills:
                io.copy_dir(SRC / "skills" / sk, dst)
            elif dst.exists() or dst.is_symlink():
                io.rm(dst)
                removed.append(f"{target}/{sk}")
        for sk, marker in RETIRED_SKILLS.items():
            dst = dest / target / sk
            if is_retired_skill(dst, marker):
                io.rm(dst)
                removed.append(f"{target}/{sk}")
    print(f"skills: {' '.join(skills)}")

    # agents
    want_agent = {"frontend-dev": has_fe, "backend-dev": has_be, "devops-dev": has_ops}
    for agent_file in sorted((SRC / "agents").glob("*.md")):
        n = agent_file.stem
        for rel, content in agent_variants(agent_file).values():
            dst = dest / rel
            if want_agent.get(n, True):
                if dst.is_symlink() or not dst.exists() or dst.read_text() != content:
                    io.rm(dst)
                    io.write(dst, content)
            elif dst.exists() or dst.is_symlink():
                io.rm(dst)
                removed.append(str(rel))

    # guardrails: hooks for all four tools + install manifest
    manifest_path = dest / ".agents" / f"{KIT}.json"
    old_manifest = read_json(manifest_path)
    install_guardrails(io, dest, not a.no_hooks, old_manifest)
    write_json(
        io,
        manifest_path,
        {
            "kit": KIT,
            "version": VERSION,
            "stacks": sorted(st),
            "hooks": not a.no_hooks,
            "claude_permissions": CLAUDE_PERMISSIONS if not a.no_hooks else {},
        },
    )
    print(f"guardrails: {'off' if a.no_hooks else 'claude copilot codex antigravity'} (kit {VERSION})")

    # rules
    rules = load_rules()
    # rule "x" belongs to stack "x"; "testing-<lang>" rules belong to their language stack
    active = {n: r for n, r in rules.items() if r.stack in st}
    codex: dict[PurePosixPath, list[Rule]] = {}
    for name, rule in rules.items():
        for fmt, (folder, pattern) in RULE_TARGETS.items():
            dst = dest / folder / pattern.format(name)
            if name in active:
                dirs = scope_dirs(dest, rule, evidence.get(rule.stack, []))
                io.write(dst, render(fmt, rule, prefixed(rule, dirs)))
            elif dst.exists():
                io.rm(dst)
                removed.append(str(dst.relative_to(dest)))
        if name in active:
            for d in scope_dirs(dest, rule, evidence.get(rule.stack, [])):
                codex.setdefault(d, []).append(rule)
    print(f"rules: {' '.join(active) or 'none'}")

    # Codex reads AGENTS.md only from repo root down to its working dir, so the root block indexes
    # the nested files and tells the agent to read the one for the folder it edits.
    # Register the root before the stale check, or a re-run deletes and re-appends its block.
    nested = {d: rs for d, rs in codex.items() if str(d) != "."}
    if nested:
        codex.setdefault(PurePosixPath("."), [])
    # Codex: nested AGENTS.md rules blocks (remove stale blocks first)
    marker = f"<!-- {KIT}:rules:start -->"
    for f in files:
        if f.name == "AGENTS.md" and marker in text(dest, f) and f.parent not in codex:
            set_block(io, dest / f, "rules", None)
            removed.append(f"{f} (rules block)")
    for d, rs in sorted(codex.items(), key=lambda kv: str(kv[0])):
        where = "this folder" if str(d) != "." else "this repository"
        body = f"# Path rules for {where} (generated by {KIT}; edit rules/*.md in the kit)\n"
        if str(d) == "." and nested:
            body += (
                "\nBefore editing files in a folder below, read that folder's AGENTS.md and follow it:\n"
                + "\n".join(
                    f"- `{n}/AGENTS.md`: {', '.join(r.name for r in nested[n])}" for n in sorted(nested, key=str)
                )
                + "\n"
            )
        body += "\n" + "\n".join(r.body.replace("\n# ", "\n## ").replace("# ", "## ", 1) for r in rs)
        set_block(io, dest / d / "AGENTS.md", "rules", body)
    if codex:
        print(
            "codex AGENTS.md rules: "
            + " ".join("AGENTS.md" if str(d) == "." else f"{d}/AGENTS.md" for d in sorted(codex, key=str))
        )

    if removed:
        print("removed: " + " ".join(removed))

    # root AGENTS.md global block (migrate pre-0.3 unnamed markers) + CLAUDE.md import
    ag = dest / "AGENTS.md"
    if ag.exists():
        old_ag = ag.read_text()
        migrated = old_ag.replace(f"<!-- {KIT}:start -->", f"<!-- {KIT}:global:start -->").replace(
            f"<!-- {KIT}:end -->", f"<!-- {KIT}:global:end -->"
        )
        if migrated != old_ag:
            io.write(ag, migrated)
    global_rules = (SRC / "AGENTS.md").read_text()
    set_block(
        io,
        dest / "AGENTS.md",
        "global",
        global_rules,
        new_file_tail="\n<!-- Project-specific rules below this line -->\n",
    )
    cm = dest / "CLAUDE.md"
    old = cm.read_text() if cm.exists() else None
    if old is None:
        io.write(cm, "@AGENTS.md\n\n# Claude-specific notes\n")
    elif not re.search(r"^@AGENTS\.md$", old, re.M):
        io.write(cm, "@AGENTS.md\n\n" + old)

    print(f"done -> {dest}")


if __name__ == "__main__":
    main()
