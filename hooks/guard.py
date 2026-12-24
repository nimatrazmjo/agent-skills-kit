#!/usr/bin/env python3
"""agent-skills-kit pre-tool guard: stops risky shell commands before an agent runs them.

Usage (from a hook): guard.py --format claude|copilot|codex|antigravity  < event.json

Decisions
  deny : never run by an agent (force push, --no-verify, rm -rf /, curl | sh)
  ask  : a human approves each call (infra changes to real environments, cloud CLI writes,
         new runtime packages in a frontend project)
Codex cannot "ask" from a hook: its `.codex/rules` prompt rules and sandbox cover those.
Stdlib only, Python 3.9+. Not a security boundary: it catches the usual forms of a command.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import sys
from pathlib import Path
from typing import Any, Optional

Decision = Optional[tuple[str, str]]  # ("deny" | "ask", reason) or None

SHELL_TOOLS = {
    "bash",
    "shell",
    "powershell",
    "execute",
    "exec_command",
    "local_shell",
    "run_command",
    "run_in_terminal",
}
OPERATORS = {"&&", "||", ";", "|", "|&", "&", "(", ")", ";;"}
WRAPPERS = {"sudo", "doas", "env", "command", "exec", "time", "nice", "nohup", "timeout", "xargs", "stdbuf"}
RUNNERS = {"npx": 1, "bunx": 1, "pnpx": 1, "uvx": 1}  # runner -> tokens to drop
RUNNER_PAIRS = {("pnpm", "exec"), ("pnpm", "dlx"), ("yarn", "dlx"), ("uv", "run"), ("poetry", "run")}
FE_DEPS = {
    "react",
    "react-dom",
    "next",
    "@angular/core",
    "vue",
    "nuxt",
    "svelte",
    "@sveltejs/kit",
    "solid-js",
    "preact",
    "astro",
    "@remix-run/react",
}

# ------------------------------------------------------------ parsing ----


def payload_commands(p: dict[str, Any]) -> list[str]:
    """Shell command strings in a hook event from any of the four tools."""
    out: list[str] = []
    name = str(p.get("tool_name") or p.get("toolName") or "").lower()
    if name in SHELL_TOOLS:
        args: Any = p.get("tool_input", p.get("toolArgs"))
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except ValueError:
                args = {"command": args}
        if isinstance(args, dict):
            cmd = args.get("command") or args.get("cmd") or args.get("CommandLine")
            if isinstance(cmd, list):
                cmd = shlex.join(str(c) for c in cmd)
            if isinstance(cmd, str):
                out.append(cmd)
    call = p.get("toolCall")
    if isinstance(call, dict) and str(call.get("name", "")).lower() in SHELL_TOOLS:
        args = call.get("args") or {}
        cmd = args.get("CommandLine") if isinstance(args, dict) else None
        if isinstance(cmd, str):
            out.append(cmd)
    return out


def tokens(cmd: str) -> list[str]:
    lx = shlex.shlex(cmd.replace("\n", " ; "), posix=True, punctuation_chars=True)
    lx.whitespace_split = True
    try:
        return list(lx)
    except ValueError:  # unbalanced quotes: fall back to plain split
        return cmd.split()


def segments(cmd: str) -> list[list[str]]:
    """Split a command line into simple commands, including $(...), `...` and sh -c '...'."""
    segs: list[list[str]] = []
    for inner in re.findall(r"\$\(([^()]*)\)|`([^`]*)`", cmd):
        for part in inner:
            if part:
                segs += segments(part)
    cur: list[str] = []
    for t in tokens(cmd):
        if t in OPERATORS or (t and set(t) <= set("&|;()<>")):
            if cur:
                segs.append(cur)
            cur = []
        else:
            cur.append(t)
    if cur:
        segs.append(cur)
    out: list[list[str]] = []
    for s in segs:
        s = strip_wrappers(s)
        if len(s) >= 3 and s[0] in {"sh", "bash", "zsh", "dash"} and s[1] in {"-c", "-lc", "-ic"}:
            out += segments(s[2])
        elif s:
            out.append(s)
    return out


def strip_wrappers(argv: list[str]) -> list[str]:
    a = list(argv)
    changed = True
    while a and changed:
        changed = False
        while a and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", a[0]):
            a.pop(0)
            changed = True
        if not a:
            break
        head = os.path.basename(a[0])
        if head in WRAPPERS:
            a.pop(0)
            while a and (a[0].startswith("-") or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", a[0])):
                flag = a.pop(0)
                if flag in {"-u", "-g", "-n", "-s", "-k", "--signal", "--kill-after", "-I", "-L", "-o", "-e"} and a:
                    a.pop(0)
            if head == "timeout" and a and re.match(r"^\d+(\.\d+)?[smhd]?$", a[0]):
                a.pop(0)
            changed = True
        elif head in RUNNERS:
            a = a[RUNNERS[head] :]
            while a and a[0].startswith("-"):
                a.pop(0)
            changed = True
        elif len(a) > 1 and (head, a[1]) in RUNNER_PAIRS:
            a = a[2:]
            changed = True
    if a:
        a[0] = os.path.basename(a[0])
    return a


def positional(argv: list[str], valued: set[str]) -> list[str]:
    """Non-flag words after argv[0], skipping values of flags listed in `valued`."""
    out: list[str] = []
    skip = False
    for t in argv[1:]:
        if skip:
            skip = False
        elif t.startswith("-"):
            skip = t in valued
        else:
            out.append(t)
    return out


# ------------------------------------------------------------- policy ----

READ_VERB = re.compile(
    r"^(describe|get|list|ls|show|head|wait|help|lookup|search|validate|simulate|estimate|check|"
    r"exists|query|version|info|read|tail|print|download|browse|what-if|test-|filter|batch-get)"
)


def git_rule(a: list[str]) -> Decision:
    pos = positional(a, {"-C", "-c", "--git-dir", "--work-tree", "--namespace"})
    sub = pos[0] if pos else ""
    if "--no-verify" in a and sub in {"commit", "push", "merge", "rebase", "am", "cherry-pick"}:
        return ("deny", "--no-verify skips the repository's git hooks; fix the failing check instead")
    if sub == "push":
        lease = any(t.startswith("--force-with-lease") or t == "--force-if-includes" for t in a)
        forced = any(t in {"--force", "-f"} or re.match(r"^-[a-zA-Z]*f[a-zA-Z]*$", t) for t in a[2:])
        plus_ref = any(t.startswith("+") for t in pos[1:])
        if (forced and not lease) or plus_ref:
            return ("deny", "force push rewrites shared history; use --force-with-lease on your own branch")
    return None


def rm_rule(a: list[str]) -> Decision:
    flags = "".join(t.lstrip("-") for t in a[1:] if t.startswith("-") and not t.startswith("--"))
    recursive = "r" in flags.lower() or "--recursive" in a
    targets = {"/", "/*", "~", "~/", "~/*", "$HOME", "${HOME}", "*", ".", "./*", ".."}
    if recursive and ("f" in flags or "--force" in a) and any(t in targets for t in a[1:]):
        return ("deny", "recursive delete of a root, home or whole working folder")
    return None


def iac_rule(a: list[str]) -> Decision:
    pos = positional(a, {"-chdir"})
    sub = pos[0] if pos else ""
    if "-auto-approve" in a or "--auto-approve" in a:
        return ("ask", f"{a[0]} with -auto-approve changes real infrastructure without review")
    if sub in {"apply", "destroy", "import", "taint", "untaint", "force-unlock"}:
        return ("ask", f"{a[0]} {sub} changes real infrastructure or state")
    if sub == "state" and len(pos) > 1 and pos[1] in {"rm", "mv", "push", "replace-provider"}:
        return ("ask", f"{a[0]} state {pos[1]} edits shared state")
    if sub == "workspace" and len(pos) > 1 and pos[1] == "delete":
        return ("ask", f"{a[0]} workspace delete removes state")
    return None


KUBE_VALUED = {
    "-n",
    "--namespace",
    "--context",
    "--kubeconfig",
    "--cluster",
    "--user",
    "-s",
    "--server",
    "--token",
    "-l",
    "--selector",
    "-o",
    "--output",
    "-f",
    "--filename",
    "-c",
    "--container",
}
KUBE_WRITE = {
    "apply",
    "create",
    "delete",
    "edit",
    "patch",
    "replace",
    "scale",
    "drain",
    "cordon",
    "uncordon",
    "taint",
    "label",
    "annotate",
    "set",
    "autoscale",
    "expose",
    "run",
}


def kubectl_rule(a: list[str]) -> Decision:
    pos = positional(a, KUBE_VALUED)
    sub = pos[0] if pos else ""
    if sub in KUBE_WRITE:
        return ("ask", f"{a[0]} {sub} changes a cluster")
    if sub == "rollout" and len(pos) > 1 and pos[1] in {"restart", "undo", "pause", "resume"}:
        return ("ask", f"{a[0]} rollout {pos[1]} changes a cluster")
    return None


def helm_rule(a: list[str]) -> Decision:
    pos = positional(a, KUBE_VALUED | {"--kube-context", "--repo", "--version", "-r"})
    sub = pos[0] if pos else ""
    if sub in {"install", "upgrade", "uninstall", "delete", "rollback", "push"}:
        return ("ask", f"helm {sub} changes a cluster or registry")
    return None


def docker_rule(a: list[str]) -> Decision:
    pos = positional(a, {"-H", "--host", "--context", "-f", "--file", "-p", "--project-name", "-t", "--tag"})
    sub = pos[0] if pos else ""
    if sub == "compose":
        pos = pos[1:]
        sub = pos[0] if pos else ""
        if sub == "push" or (sub == "down" and ("-v" in a or "--volumes" in a)):
            return ("ask", f"docker compose {sub} pushes images or deletes volumes")
        return None
    if sub == "push" or (sub in {"build", "buildx"} and "--push" in a):
        return ("ask", "pushes an image to a registry (tags are immutable: see skill docker)")
    if "prune" in pos or (sub == "volume" and len(pos) > 1 and pos[1] in {"rm", "remove"}):
        return ("ask", "deletes images, containers or volumes")
    return None


def cloud_rule(a: list[str]) -> Decision:
    tool = a[0]
    pos = positional(
        a,
        {
            "--profile",
            "--region",
            "--output",
            "--query",
            "-g",
            "--resource-group",
            "--subscription",
            "--project",
            "--zone",
            "--format",
            "-n",
            "--name",
            "--account",
            "--location",
            "-l",
            "-o",
            "--filter",
            "--limit",
            "--sort-by",
            "--ids",
            "--tags",
        },
    )
    if not pos:
        return None
    if tool == "aws":
        svc, op = pos[0], (pos[1] if len(pos) > 1 else "")
        if svc in {"configure", "sso", "login", "logout", "help", "sts"} or not op:
            return None
        if svc == "s3":
            return None if op == "ls" else ("ask", f"aws s3 {op} changes cloud storage")
        return None if READ_VERB.match(op) else ("ask", f"aws {svc} {op} changes cloud resources")
    if pos[0] in {"login", "logout", "config", "auth", "info", "version", "help", "account", "components", "init"}:
        return None
    verb = pos[-1]
    if READ_VERB.match(verb) or verb in {"get-credentials", "print-access-token"}:
        return None
    return ("ask", f"{tool} {' '.join(pos)} changes cloud resources")


def deploy_rule(a: list[str]) -> Decision:
    pos = positional(a, {"--stack", "-s", "--app", "--profile"})
    sub = pos[0] if pos else ""
    tool = a[0]
    if tool == "ansible-playbook" and not ({"--check", "-C", "--syntax-check", "--list-tasks"} & set(a)):
        return ("ask", "ansible-playbook without --check changes hosts")
    argo_write = {"sync", "delete", "rollback", "set", "create", "terminate-op", "patch"}
    if tool == "argocd" and sub == "app" and len(pos) > 1 and pos[1] in argo_write:
        return ("ask", f"argocd app {pos[1]} changes a cluster")
    if tool == "pulumi" and sub in {"up", "update", "destroy", "import", "refresh", "cancel"}:
        return ("ask", f"pulumi {sub} changes real infrastructure")
    if tool == "cdk" and sub in {"deploy", "destroy", "import"}:
        return ("ask", f"cdk {sub} changes real infrastructure")
    return None


def find_up(start: Path, names: tuple[str, ...]) -> Path | None:
    for d in (start, *start.parents):
        if any((d / n).exists() for n in names):
            return d
    return None


def is_frontend(pkg_dir: Path) -> bool:
    try:
        data = json.loads((pkg_dir / "package.json").read_text())
    except (OSError, ValueError):
        return False
    deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
    return bool(FE_DEPS & set(deps))


def repo_has_frontend(root: Path) -> bool:
    for dirpath, dirnames, filenames in os.walk(root):
        rel = Path(dirpath).relative_to(root)
        dirnames[:] = [d for d in dirnames if d not in {"node_modules", ".git", "dist", "build"} and len(rel.parts) < 3]
        if "package.json" in filenames and is_frontend(Path(dirpath)):
            return True
    return False


def install_rule(a: list[str], cwd: Path) -> Decision:
    tool = a[0]
    pos = positional(a, {"--filter", "-F", "-C", "--dir", "--prefix", "--cwd", "--workspace", "-w", "--registry"})
    sub = pos[0] if pos else ""
    if not (
        (tool in {"pnpm", "yarn", "bun"} and sub == "add")
        or (tool == "npm" and sub in {"install", "i", "add", "isntall", "in"} and len(pos) > 1)
    ):
        return None
    if any(t in {"-g", "--global", "--location=global"} for t in a):
        return ("ask", f"{tool} global install changes the machine, not the project")
    if any(t in {"-D", "--save-dev", "--dev", "-d"} for t in a):
        return None  # tooling: allowed, but say why (AGENTS.md)
    target = cwd
    for i, t in enumerate(a):
        if t in {"-C", "--dir", "--prefix", "--cwd"} and i + 1 < len(a):
            target = (cwd / a[i + 1]).resolve()
    pkg = find_up(target, ("package.json",))
    reason = f"new runtime package ({' '.join(pos[1:])}) in a frontend project: ask the user first (AGENTS.md)"
    if pkg and is_frontend(pkg):
        return ("ask", reason)
    workspace = pkg and ((pkg / "pnpm-workspace.yaml").exists() or "workspaces" in (pkg / "package.json").read_text())
    if workspace and pkg and repo_has_frontend(pkg):
        return ("ask", reason)
    return None


def decide(cmd: str, cwd: Path) -> Decision:
    if re.search(r"\b(curl|wget)\b[^|;&]*\|\s*(sudo\s+)?(ba|z|da)?sh\b", cmd):
        return ("deny", "piping a download into a shell runs unreviewed code")
    found: list[tuple[str, str]] = []
    for a in segments(cmd):
        head = a[0]
        rule: Decision = None
        if head == "git":
            rule = git_rule(a)
        elif head == "rm":
            rule = rm_rule(a)
        elif head in {"terraform", "tofu", "terragrunt"}:
            rule = iac_rule(a)
        elif head in {"kubectl", "oc", "kubecolor"}:
            rule = kubectl_rule(a)
        elif head == "helm":
            rule = helm_rule(a)
        elif head in {"docker", "podman"}:
            rule = docker_rule(a)
        elif head in {"aws", "az", "gcloud"}:
            rule = cloud_rule(a)
        elif head in {"ansible-playbook", "argocd", "pulumi", "cdk"}:
            rule = deploy_rule(a)
        elif head in {"npm", "pnpm", "yarn", "bun"}:
            rule = install_rule(a, cwd)
        if rule:
            found.append(rule)
    for d in ("deny", "ask"):
        hit = [r for k, r in found if k == d]
        if hit:
            return (d, "; ".join(dict.fromkeys(hit)))
    return None


# ------------------------------------------------------------- output ----


def emit(fmt: str, decision: str, reason: str) -> int:
    msg = f"agent-skills-kit guard: {reason}."
    if decision == "ask":
        msg += " Show the user the exact command and target, then run it only after a yes."
    if fmt == "antigravity":  # must exit 0 with JSON, failures are fail-open
        print(json.dumps({"decision": "force_ask" if decision == "ask" else "deny", "reason": msg}))
        return 0
    if fmt == "codex":
        if decision == "deny":
            print(msg, file=sys.stderr)
            return 2
        return 0  # Codex hooks cannot ask: .codex/rules prompt rules + sandbox handle it
    specific = {"hookEventName": "PreToolUse", "permissionDecision": decision, "permissionDecisionReason": msg}
    if fmt == "copilot":
        print(
            json.dumps(
                {"permissionDecision": decision, "permissionDecisionReason": msg, "hookSpecificOutput": specific}
            )
        )
    else:
        print(json.dumps({"hookSpecificOutput": specific}))
    if decision == "deny":
        print(msg, file=sys.stderr)
        return 2
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--format", choices=["claude", "copilot", "codex", "antigravity"], required=True)
    ap.add_argument("--command", help="check this command instead of reading a hook event (testing)")
    args = ap.parse_args(argv)
    if args.command is not None:
        cmds, cwd = [args.command], Path.cwd()
    else:
        try:
            p = json.loads(sys.stdin.read() or "{}")
        except ValueError:
            return 0
        if not isinstance(p, dict):
            return 0
        # Copilot CLI also runs .claude/settings.json hooks; its own .github/hooks entry handles it
        if args.format == "claude" and "toolName" in p:
            return 0
        cmds = payload_commands(p)
        cwd = Path(str(p.get("cwd") or os.getcwd()))
    for c in cmds:
        d = decide(c, cwd)
        if d:
            return emit(args.format, *d)
    if args.format == "antigravity":
        print("{}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
