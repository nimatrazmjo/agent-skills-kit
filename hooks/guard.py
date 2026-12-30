#!/usr/bin/env python3
"""agent-skills-kit pre-tool guard: stops risky shell commands before an agent runs them.

Usage (from a hook): guard.py --format claude|copilot|codex|antigravity  < event.json

Decisions
  deny : never run by an agent (force push, --no-verify, rm -rf /, curl | sh)
  ask  : a human approves each call (infra changes to real environments, cloud CLI writes,
         new runtime packages in a frontend project)
Codex cannot "ask" from a hook: its `.codex/rules` prompt rules and sandbox cover those.
Also asks before commands that print secrets or tokens, run database migrations or `terraform test`,
open a shell in a cluster, or push release tags (they can trigger a deploy).
Stdlib only, Python 3.9+.

Not a security boundary: it reads the command line only. It cannot see inside scripts, `make`,
package.json scripts, aliases, variables, interpreters (`python -c`) or piped stdin, and it does
not know which environment a command targets. It cannot tell that a branch auto-deploys (CI or
GitOps), so a plain `git push` or `gh pr merge` passes: protect those branches on the server.
Use least-privilege credentials for real protection.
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
RUNNER_VALUED = {"--with", "--project", "--python", "-p", "--package", "--directory", "--env-file", "--group"}
# flags that take a separate value, per wrapper (`sudo -n` takes none, `nice -n` takes one)
WRAPPER_VALUED = {
    "sudo": {"-u", "-g", "-p", "-C", "-h", "-U", "-r", "-t"},
    "doas": {"-u", "-C"},
    "env": {"-u", "-C"},
    "nice": {"-n"},
    "timeout": {"-s", "-k", "--signal", "--kill-after"},
    "xargs": {"-I", "-L", "-n", "-P", "-E", "-d", "-s"},
    "stdbuf": {"-i", "-o", "-e"},
}
SHELLS = {"sh", "bash", "zsh", "dash"}
KEYWORDS = {"if", "then", "else", "elif", "fi", "do", "done", "while", "until", "!", "{", "}"}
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
        if not s:
            continue
        nested = nested_command(s)
        if nested is None:
            out.append(s)
        else:
            out += segments(nested)
    return out


def nested_command(a: list[str]) -> str | None:
    """The command string carried by `sh -c`, `eval` or `ssh host`."""
    if a[0] in SHELLS:
        for i, t in enumerate(a[1:], 1):
            if not t.startswith("-"):
                return None  # a script file: its content is not visible here
            if re.match(r"^-[a-zA-Z]*c[a-zA-Z]*$", t):
                rest = [x for x in a[i + 1 :] if not x.startswith("-")]
                return rest[0] if rest else None
    if a[0] == "eval":
        return " ".join(a[1:])
    if a[0] == "ssh":
        valued = {"-i", "-p", "-o", "-l", "-F", "-J", "-L", "-R", "-D"}
        i = 1
        while i < len(a) and a[i].startswith("-"):
            i += 2 if a[i] in valued else 1
        return " ".join(a[i + 1 :]) or None
    return None


def strip_wrappers(argv: list[str]) -> list[str]:
    a = list(argv)
    changed = True
    while a and changed:
        changed = False
        while a and (a[0] in KEYWORDS or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", a[0])):
            a.pop(0)
            changed = True
        if not a:
            break
        head = os.path.basename(a[0])
        if head in WRAPPERS:
            a.pop(0)
            while a and (a[0].startswith("-") or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", a[0])):
                if a.pop(0) in WRAPPER_VALUED.get(head, set()) and a:
                    a.pop(0)
            if head == "timeout" and a and re.match(r"^\d+(\.\d+)?[smhd]?$", a[0]):
                a.pop(0)
            changed = True
        elif head in RUNNERS or (len(a) > 1 and (head, a[1]) in RUNNER_PAIRS):
            a = a[RUNNERS.get(head, 2) :]
            while a and a[0].startswith("-"):
                if a.pop(0) in RUNNER_VALUED and a:
                    a.pop(0)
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


def short_no_verify(flag: str) -> bool:
    """`git commit -n` alone or in a cluster; letters after a value flag (-m...) are its value."""
    if not re.match(r"^-[a-zA-Z]", flag):
        return False
    return "n" in re.split(r"[mFCct]", flag[1:])[0]


def git_rule(a: list[str]) -> Decision:
    pos = positional(a, {"-C", "-c", "--git-dir", "--work-tree", "--namespace"})
    sub = pos[0] if pos else ""
    skips = "--no-verify" in a and sub in {"commit", "push", "merge", "rebase", "am", "cherry-pick"}
    if skips or (sub == "commit" and any(short_no_verify(t) for t in a)):
        return ("deny", "--no-verify skips the repository's git hooks; fix the failing check instead")
    if sub == "push":
        lease = any(t.startswith("--force-with-lease") or t == "--force-if-includes" for t in a)
        forced = any(t in {"--force", "-f"} or re.match(r"^-[a-zA-Z]*f[a-zA-Z]*$", t) for t in a[2:])
        plus_ref = any(t.startswith("+") for t in pos[1:])
        if "--mirror" in a:
            return ("deny", "git push --mirror overwrites and deletes remote branches")
        deleting = "--delete" in a or "-d" in a
        if any(r in {":main", ":master"} or (deleting and r in {"main", "master"}) for r in pos[2:]):
            return ("deny", "deleting the main branch on a remote")
        if (forced and not lease) or plus_ref:
            return ("deny", "force push rewrites shared history; use --force-with-lease on your own branch")
        tag = any(re.match(r"^(refs/tags/.+|v\d+\.\d+\.\d+(-[\w.]+)?)$", r.split(":")[-1]) for r in pos[2:])
        if tag or "--tags" in a or "--follow-tags" in a:
            return ("ask", "pushing tags can trigger a release or deploy pipeline")
    return None


def rm_rule(a: list[str]) -> Decision:
    flags = "".join(t.lstrip("-") for t in a[1:] if t.startswith("-") and not t.startswith("--"))
    recursive = "r" in flags.lower() or "--recursive" in a
    homes = {"/", "/*"} | {h + t for h in ("~", "$HOME", "${HOME}") for t in ("", "/", "/*")}
    forced = "f" in flags or "--force" in a
    targets = homes | ({"*", ".", "./*", ".."} if forced else set())
    if recursive and any(t in targets for t in a[1:]):
        return ("deny", "recursive delete of a root, home or whole working folder")
    return None


def iac_rule(a: list[str]) -> Decision:
    pos = positional(a, {"-chdir"})
    if a[0] == "terragrunt":
        pos = [p for p in pos if p not in {"run", "run-all", "stack"}]
    sub = pos[0] if pos else ""
    if "-auto-approve" in a or "--auto-approve" in a:
        return ("ask", f"{a[0]} with -auto-approve changes real infrastructure without review")
    if sub in {"apply", "destroy", "import", "taint", "untaint", "force-unlock"}:
        return ("ask", f"{a[0]} {sub} changes real infrastructure or state")
    if sub == "test":
        return ("ask", f"{a[0]} test can create real resources (run blocks default to apply)")
    if sub == "refresh":
        return ("ask", f"{a[0]} refresh rewrites state")
    if sub == "state" and len(pos) > 1 and pos[1] in {"rm", "mv", "push", "replace-provider"}:
        return ("ask", f"{a[0]} state {pos[1]} edits shared state")
    if sub == "workspace" and len(pos) > 1 and pos[1] == "delete":
        return ("ask", f"{a[0]} workspace delete removes state")
    if sub == "init" and {"-migrate-state", "-force-copy"} & set(a):
        return ("ask", f"{a[0]} init rewrites remote state")
    prints = (sub == "output" and {"-json", "-raw"} & set(a)) or (sub == "show" and "-json" in a)
    if prints or pos[:2] == ["state", "pull"]:
        return ("ask", "prints state or output values, including sensitive ones, into the conversation")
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
    "exec",
    "cp",
    "debug",
}


KUBE_READ = {"get", "describe", "logs", "diff", "explain", "top", "version", "config", "auth", "wait", "events"}


def kubectl_rule(a: list[str]) -> Decision:
    pos = positional(a, KUBE_VALUED)
    # skip values of flags not listed in KUBE_VALUED (`--as admin delete`): start at the first known verb
    for i, word in enumerate(pos):
        if word in KUBE_WRITE | KUBE_READ | {"rollout"}:
            pos = pos[i:]
            break
    sub = pos[0] if pos else ""
    if sub in KUBE_WRITE:
        return ("ask", f"{a[0]} {sub} changes a cluster")
    if sub == "rollout" and len(pos) > 1 and pos[1] in {"restart", "undo", "pause", "resume"}:
        return ("ask", f"{a[0]} rollout {pos[1]} changes a cluster")
    if pos[:2] == ["config", "view"] and "--raw" in a:
        return ("ask", "prints cluster credentials into the conversation")
    secret = any(re.match(r"^secrets?(/|$|,)", p) for p in pos[1:])
    printed = any(re.search(r"yaml|json|go-template", t) for t in output_values(a))
    if sub == "get" and secret and printed:
        return ("ask", "prints secret values into the conversation")
    return None


def output_values(a: list[str]) -> list[str]:
    out: list[str] = []
    for i, t in enumerate(a):
        if t in {"-o", "--output"} and i + 1 < len(a):
            out.append(a[i + 1])
        elif t.startswith("--output="):
            out.append(t[9:])
        elif t.startswith("-o") and len(t) > 2:
            out.append(t[2:].lstrip("="))
    return out


def helm_rule(a: list[str]) -> Decision:
    pos = positional(a, KUBE_VALUED | {"--kube-context", "--repo", "--version", "-r"})
    sub = pos[0] if pos else ""
    if pos[:2] in (["get", "values"], ["get", "all"]):
        return ("ask", "release values can contain secrets")
    if sub in {"install", "upgrade", "uninstall", "delete", "rollback", "push", "test"}:
        return ("ask", f"helm {sub} changes a cluster or registry")
    return None


def docker_rule(a: list[str]) -> Decision:
    pos = positional(a, {"-H", "--host", "--context", "-f", "--file", "-p", "--project-name", "-t", "--tag"})
    sub = pos[0] if pos else ""
    if a[0] == "docker-compose" or sub == "compose":
        pos = pos[1:] if sub == "compose" else pos
        sub = pos[0] if pos else ""
        if sub == "push" or (sub == "down" and ("-v" in a or "--volumes" in a)):
            return ("ask", f"docker compose {sub} pushes images or deletes volumes")
        safe = {"--quiet", "-q", "--services", "--volumes", "--images", "--profiles"}
        if sub == "config" and not safe & set(a):
            return ("ask", "docker compose config prints the resolved environment, including secrets")
        return None
    if pos[:3] == ["buildx", "imagetools", "create"] and "--dry-run" not in a:
        return ("ask", "writes image tags to a registry")
    pushing = sub == "push" or pos[:2] in (["image", "push"], ["manifest", "push"])
    if pushing or (sub in {"build", "buildx"} and "--push" in a):
        return ("ask", "pushes an image to a registry (tags are immutable: see skill docker)")
    if "prune" in pos or (sub == "volume" and len(pos) > 1 and pos[1] in {"rm", "remove"}):
        return ("ask", "deletes images, containers or volumes")
    return None


WRITE_WORDS = {"delete", "create", "update", "destroy", "remove", "purge", "terminate"}


AWS_SECRET_OPS = {
    "secretsmanager": {"get-secret-value", "batch-get-secret-value"},
    "configure": {"export-credentials"},
    "ecr": {"get-login-password"},
    "lambda": {"get-function", "get-function-configuration"},  # environment variables
    "ecs": {"describe-task-definition"},
}


def reads_secret(tool: str, pos: list[str], a: list[str]) -> bool:
    words = set(pos)
    if tool == "aws":
        svc, op = pos[0], (pos[1] if len(pos) > 1 else "")
        if svc == "ssm":
            return op.startswith("get-parameter") and "--with-decryption" in a
        if svc == "sts":
            return op.startswith("assume-role") or op in {"get-session-token", "get-federation-token"}
        return op in AWS_SECRET_OPS.get(svc, set())
    if tool == "az":
        if pos[:2] == ["keyvault", "secret"]:
            return bool({"show", "download"} & words)
        if words & {"show-connection-string", "list-connection-strings", "get-access-token"}:
            return True
        if {"appsettings", "connection-string"} & words and "list" in words:
            return True
        if pos[:2] == ["acr", "credential"]:
            return "show" in words
        return "list-keys" in words or ("keys" in words and "list" in words)
    if words & {"print-access-token", "print-identity-token"}:
        return True
    return "secrets" in words and "access" in words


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
    if reads_secret(tool, pos, a):
        return ("ask", "prints secret values into the conversation")
    if tool == "aws":
        svc, op = pos[0], (pos[1] if len(pos) > 1 else "")
        if svc in {"configure", "sso", "login", "logout", "help", "sts"} or not op:
            return None
        if svc == "s3":
            return None if op == "ls" else ("ask", f"aws s3 {op} changes cloud storage")
        return None if READ_VERB.match(op) else ("ask", f"aws {svc} {op} changes cloud resources")
    if pos[0] in {"login", "logout", "config", "auth", "info", "version", "help", "account", "components", "init"}:
        return None
    if tool == "az" and pos[:2] == ["aks", "get-credentials"] and "--admin" in a:
        return ("ask", "fetches cluster-admin credentials that bypass Entra ID")
    verb = pos[-1]
    offline = {"build", "build-params", "lint", "decompile", "format", "version", "list-versions"}
    if tool == "az" and ("what-if" in pos or (pos[0] == "bicep" and len(pos) > 1 and pos[1] in offline)):
        return None
    if WRITE_WORDS & set(pos):  # a resource named like a read verb must not hide the write
        return ("ask", f"{tool} {' '.join(pos)} changes cloud resources")
    if READ_VERB.match(verb) or verb == "get-credentials":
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
    argo_policy = r"^(create|delete|edit|set|add-|remove-|allow-|deny-)"
    if tool == "argocd" and sub in {"appset", "proj"} and len(pos) > 1 and re.match(argo_policy, pos[1]):
        return ("ask", f"argocd {sub} {pos[1]} changes what Argo CD may deploy")
    if tool == "pulumi" and sub in {"up", "update", "destroy", "import", "refresh", "cancel"}:
        return ("ask", f"pulumi {sub} changes real infrastructure")
    if tool == "cdk" and sub in {"deploy", "destroy", "import"}:
        return ("ask", f"cdk {sub} changes real infrastructure")
    return None


def ansible_secret_rule(a: list[str]) -> Decision:
    pos = positional(a, {"-i", "--inventory", "--vault-password-file", "--vault-id"})
    shows_vault = a[0] == "ansible-vault" and pos[:1] in (["view"], ["decrypt"])
    if shows_vault or (a[0] == "ansible-inventory" and {"--list", "--host"} & set(a)):
        return ("ask", "prints decrypted secrets into the conversation")
    return None


def bq_rule(a: list[str]) -> Decision:
    pos = positional(a, {"--project_id", "--location", "--format", "--dataset_id"})
    sub = pos[0] if pos else ""
    writes = {"rm", "mk", "load", "cp", "insert", "update", "extract", "truncate"}
    if sub in writes or sub.endswith("-iam-policy-binding") or sub == "set-iam-policy":
        return ("ask", f"bq {sub} changes BigQuery data or access")
    if sub == "query" and "--dry_run" not in a:
        dml = r"\b(insert|update|delete|merge|drop|truncate|alter|create|grant|revoke)\b"
        saves = any(t.startswith("--destination_table") for t in a)
        if saves or re.search(dml, " ".join(pos[1:]), re.I):
            return ("ask", "bq query writes data")
    return None


def ansible_rule(a: list[str]) -> Decision:
    if {"--check", "-C", "--version", "--help", "-h", "--list-hosts", "--syntax-check"} & set(a):
        return None
    if a[0] == "ansible":
        module = next((a[i + 1] for i, t in enumerate(a[:-1]) if t in {"-m", "--module-name"}), "command")
        if module.split(".")[-1] in {"ping", "setup", "gather_facts", "debug"}:
            return None
    return ("ask", f"{a[0]} changes hosts")


def tool_rule(a: list[str]) -> Decision:
    """Registry, GitOps, storage, CI-trigger and secret-store CLIs."""
    pos = positional(a, {"-n", "--namespace", "--context", "--kubeconfig", "-R", "--repo", "-h", "-o", "--ref"})
    tool, sub = a[0], (pos[0] if pos else "")
    writes = {
        "flux": {"create", "delete", "reconcile", "suspend", "resume", "bootstrap", "install", "uninstall", "push"},
        "crane": {"push", "delete", "tag", "copy", "cp", "append", "mutate"},
        "skopeo": {"copy", "delete", "sync"},
    }
    if sub in writes.get(tool, set()):
        return ("ask", f"{tool} {sub} changes a cluster or registry")
    if tool == "gsutil" and sub not in {"", "ls", "stat", "du", "hash", "help", "version"}:
        return ("ask", f"gsutil {sub} changes or copies cloud storage")
    if tool == "glab" and pos[:2] in (["ci", "run"], ["ci", "trigger"], ["pipeline", "run"]):
        return ("ask", "starts a pipeline that may deploy")
    if tool == "gh" and pos[:2] == ["workflow", "run"]:
        return ("ask", "gh workflow run triggers a pipeline that may deploy")
    if tool == "gh" and pos[:2] == ["run", "rerun"]:
        return ("ask", "gh run rerun repeats a pipeline that may deploy")
    release_writes = {"create", "delete", "delete-asset", "edit", "upload"}
    if tool == "gh" and sub == "release" and len(pos) > 1 and pos[1] in release_writes:
        return ("ask", f"gh release {pos[1]} changes a published release and may trigger a deploy")
    if tool == "vault" and (sub == "read" or pos[:2] == ["kv", "get"]):
        return ("ask", "prints secret values into the conversation")
    return None


MIGRATORS = {
    "alembic": {"upgrade", "downgrade", "stamp"},
    "django-admin": {"migrate", "flush"},
    "manage.py": {"migrate", "flush"},
    "prisma": {"migrate", "db"},
    "typeorm": {"migration:run", "migration:revert", "schema:sync", "schema:drop"},
    "typeorm-ts-node-commonjs": {"migration:run", "migration:revert", "schema:sync", "schema:drop"},
    "drizzle-kit": {"push", "migrate", "drop"},
    "knex": {"migrate:latest", "migrate:up", "migrate:down", "migrate:rollback"},
    "sequelize": {"db:migrate", "db:migrate:undo", "db:migrate:undo:all", "db:drop"},
    "flyway": {"migrate", "clean", "undo", "repair"},
    "liquibase": {"update", "rollback", "drop-all", "dropAll"},
    "dbmate": {"up", "down", "migrate", "rollback", "drop"},
    "goose": {"up", "down", "reset", "redo"},
}


def migration_rule(a: list[str]) -> Decision:
    if a[0] in {"python", "python3", "pnpm", "yarn", "bun"}:
        a = [os.path.basename(t) for t in a[1:] if t != "-m"] or a
    tool = a[0]
    if tool not in MIGRATORS or {"--sql", "--plan", "--check", "--help"} & set(a):
        return None
    pos = positional(a, {"-c", "--config", "-n", "--name", "-x", "-d", "--dataSource", "--settings", "--schema"})
    sub = next((p for p in pos if p in MIGRATORS[tool]), "")
    if not sub:
        return None
    if tool == "prisma" and pos[:2] not in (
        ["migrate", "deploy"],
        ["migrate", "dev"],
        ["migrate", "reset"],
        ["migrate", "resolve"],
        ["db", "push"],
        ["db", "execute"],
        ["db", "seed"],
    ):
        return None
    return ("ask", f"{tool} {sub} changes a database: check which one it targets")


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
    piped = r"\b(curl|wget)\b[^|;&]*\|\s*((sudo|env)(\s+-\S+(\s+[a-z_]+)?)*\s+)?(ba|z|da)?sh\b"
    substituted = r"(\b(ba|z|da)?sh|\bsource)\s+(-\S+\s+)*<\(\s*(curl|wget)\b"
    if re.search(piped, cmd) or re.search(substituted, cmd):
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
        elif head in {"docker", "podman", "docker-compose"}:
            rule = docker_rule(a)
        elif head in {"aws", "az", "gcloud"}:
            rule = cloud_rule(a)
        elif head in {"ansible-vault", "ansible-inventory"}:
            rule = ansible_secret_rule(a)
        elif head == "bq":
            rule = bq_rule(a)
        elif head in {"ansible", "ansible-pull"}:
            rule = ansible_rule(a)
        elif head in {"flux", "crane", "skopeo", "gsutil", "gh", "glab", "vault"}:
            rule = tool_rule(a)
        elif head in {"ansible-playbook", "argocd", "pulumi", "cdk"}:
            rule = deploy_rule(a)
        elif head in {"npm", "pnpm", "yarn", "bun"}:
            rule = install_rule(a, cwd)
        for hit_rule in (rule, migration_rule(a)):
            if hit_rule:
                found.append(hit_rule)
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
