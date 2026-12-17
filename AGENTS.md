# Agent Rules (global)

Read by Codex, Antigravity, GitHub Copilot directly. Claude Code reads it via `@AGENTS.md` in CLAUDE.md.
Keep this file short: it is loaded on EVERY request. Stack-specific detail lives in skills.

## Working mode
- Do not guess. If requirement, stack version, or contract is unclear: ask before coding.
- For any task touching more than one layer (FE + BE, or 2+ services): use the `orchestrator` skill.
- Before writing framework code: use the matching stack skill (`angular`, `react`, `nestjs`, `fastapi`, `django`).
- Before infra/pipeline work: use `devops-core` + the tool skill (`docker`, `docker-compose`, `kubernetes`, `helm`, `terraform`, `opentofu`, `ansible`, `github-actions`, `gitlab-ci`, `azure-pipelines`, `argocd`, `aws`, `azure`, `gcp`, `observability`, `devsecops`).
- Check installed versions (package.json / pyproject.toml / requirements*.txt) before using version-specific APIs.
- Small diffs. No unrelated refactors. No new dependency without saying why.

## Quality gates (run before saying "done")
- Build, lint, type-check, tests for every touched project. Report real output; never claim pass without running.
- New behaviour => new or updated test.

## Infrastructure safety (hard rule)
- Never run a command that changes a real environment without the user's explicit approval in this conversation: `apply`, `destroy`, `kubectl apply/delete`, `helm upgrade/uninstall`, `argocd app sync`, `ansible-playbook` without `--check`, cloud CLI create/update/delete, `docker push`.
- Show the exact command, target (context/account/subscription/project/workspace), and plan/diff first.
- Read-only commands (`plan`, `validate`, `lint`, `template`, `diff`, `--check`, `get`, `describe`) are allowed.

## Security
- No secrets in code, logs, or commits. Config via env.
- Validate all external input at the boundary (DTO / schema / serializer).
- Parameterized queries only.

## Git
- Conventional Commits: `<type>(scope): <description>`; lowercase, imperative, no period.
- Commit / push only when asked.

## Communication
- Be concise. List unresolved questions at the end of every plan.
