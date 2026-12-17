# agent-skills-kit

One source of skills/rules for Claude Code, GitHub Copilot, OpenAI Codex, Google Antigravity, with an orchestrator for full-stack + DevOps work.

## Design: layers, one skill per framework/tool

| Layer | Skills | Loaded |
|---|---|---|
| Global rules | `AGENTS.md` (incl. infra safety rule) | always (keep short) |
| Process | `orchestrator`, `api-contract`, `code-review` | on demand |
| Layer core | `frontend-core`, `backend-core`, `devops-core`, `devsecops` | with any stack of that layer |
| Language | `typescript` (strict+, Zod, typescript-eslint, Prettier, pnpm, Vitest), `python` (3.12+, mypy --strict, ruff, uv, pytest) | with every framework of that language |
| Frontend | `angular`, `react` | on demand, by description |
| Backend | `nestjs`, `fastapi`, `django` | on demand |
| Containers | `docker`, `docker-compose`, `kubernetes`, `helm` | on demand |
| IaC | `terraform`, `opentofu`, `ansible` | on demand |
| CI/CD | `github-actions`, `gitlab-ci`, `azure-pipelines`, `argocd` | on demand |
| Cloud / ops | `aws`, `azure`, `gcp`, `observability` | on demand |
| Roles | `agents/frontend-dev`, `backend-dev`, `devops-dev`, `reviewer` | subagents (Claude, Copilot) |

Why not one full-stack skill: skills load on demand by description, so a full-stack skill puts unrelated and conflicting patterns into context.
Why not just FE/BE/Ops: the patterns differ by framework and tool, not by layer. Shared rules go in `*-core`.
Why a language layer: Angular, React and NestJS share the same TypeScript rules, and FastAPI and Django share the same Python typing rules. Each framework skill says "builds on `typescript`/`python`" and adds only its own type specifics, such as Angular `strictTemplates`, Nest decorator metadata and `django-stubs`.

Orchestrator order: contract -> backend -> frontend -> devops -> review.
Safety: agents never apply/upgrade/delete/sync/push against real environments without explicit user approval. Read-only commands such as plan, lint and diff are allowed.

## Install into a project

```bash
~/agent-skills-kit/sync.sh /path/to/project                 # auto-detect
~/agent-skills-kit/sync.sh /path/to/project --stacks react,nestjs,docker,terraform,github-actions,aws
~/agent-skills-kit/sync.sh /path/to/project --all --link    # symlink, local only
```

Language skills are added automatically with their frameworks, or detected from `tsconfig*.json` / `pyproject.toml` / `uv.lock`. Auto-detection also uses `package.json`, `pyproject.toml`/`requirements*.txt`, `Dockerfile`, compose files, `Chart.yaml`, `kustomization.yaml`/k8s YAML, `*.tf`/`*.tofu`, `ansible.cfg`/roles, `.github/workflows`, `.gitlab-ci.yml`, `azure-pipelines.yml`, `argoproj.io` manifests, cloud providers in IaC/`*.bicep`/`cdk.json`, and OpenTelemetry/Prometheus config.

| Output | Used by |
|---|---|
| `.agents/skills/*` | Codex, Antigravity, Copilot |
| `.claude/skills/*` | Claude Code |
| `.claude/agents/*.md` | Claude Code subagents |
| `.github/agents/*.agent.md` | Copilot custom agents |
| `AGENTS.md` (managed block) | Codex, Antigravity, Copilot; Claude via `@AGENTS.md` in `CLAUDE.md` |

You can run it again safely: it replaces only the managed block and the kit skill folders, and removes kit skills/agents that are no longer selected. Your own skills are not touched. Project-specific rules go outside the markers.

Separate repos (FE / BE / infra): run it in each repo.

### Terraform official skills
Our `terraform` skill holds the team baseline. Also install HashiCorp's official skills:
- Claude Code: `claude plugin marketplace add hashicorp/agent-skills`, then install the terraform plugin
- Others: `npx skills add hashicorp/agent-skills/plugins/terraform/skills/<skill>`

## Add a stack
1. Add `skills/<name>/SKILL.md`. Its frontmatter `description` says what the skill does and when to use it.
2. Add `<name>` to `FE_STACKS`, `BE_STACKS` or `OPS_STACKS` and add a detection rule in `detect()` in `sync.sh`.

## Sources (checked 2026-12)
- Skill paths: [Copilot](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills), [VS Code](https://code.visualstudio.com/docs/agents/reference/agent-skills-reference), [Codex](https://developers.openai.com/codex/skills), [Antigravity skills](https://antigravity.google/docs/skills), [Antigravity rules](https://antigravity.google/docs/rules)
- Angular: angular/angular `packages/core/resources/best-practices.md`
- typescript-eslint typed linting: [docs](https://typescript-eslint.io/getting-started/typed-linting)
- NestJS + Vitest/SWC: [recipe](https://docs.nestjs.com/recipes/swc)
- pnpm in Docker: [pnpm.io/docker](https://pnpm.io/docker)
- uv in Docker: [astral-sh/uv-docker-example](https://github.com/astral-sh/uv-docker-example)
- Terraform: [hashicorp/agent-skills](https://github.com/hashicorp/agent-skills)
- OpenTofu: [state encryption docs](https://opentofu.org/docs/language/state/encryption/)
- GitHub Actions: [secure use reference](https://docs.github.com/en/actions/reference/security/secure-use), [pull_request_target](https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target)
- GitLab CI: [ID token OIDC](https://docs.gitlab.com/ci/secrets/id_token_authentication/), [cloud services](https://docs.gitlab.com/ci/cloud_services/)
- Argo CD: [best practices](https://argo-cd.readthedocs.io/en/latest/user-guide/best_practices/)
- Community DevOps skill sets reviewed: Jeffallan/claude-skills, akin-ozer/cc-devops-skills, pedronauck/skills
