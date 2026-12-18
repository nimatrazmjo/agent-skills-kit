# agent-skills-kit

One source of skills/rules for Claude Code, GitHub Copilot, OpenAI Codex, Google Antigravity, with an orchestrator for full-stack + DevOps work.

## Design: layers, one skill per framework/tool

| Layer | Skills | Loaded |
|---|---|---|
| Global rules | `AGENTS.md` (incl. infra safety rule) | always (keep short) |
| Process | `orchestrator`, `api-contract`, `code-review`, `project-structure` | on demand |
| Layer core | `frontend-core`, `backend-core`, `devops-core`, `devsecops`, `renovate` (version pinning) | with any stack of that layer |
| Language | `typescript` (strict+, Zod, typescript-eslint, Prettier, pnpm, Vitest), `python` (3.12+, mypy --strict, ruff, uv, pytest) | with every framework of that language |
| Frontend | `angular`, `react` | on demand, by description |
| Backend | `nestjs`, `fastapi`, `django` | on demand |
| Containers | `docker`, `docker-compose`, `kubernetes`, `helm` | on demand |
| IaC | `terraform`, `opentofu`, `ansible` | on demand |
| CI/CD | `github-actions`, `gitlab-ci`, `azure-pipelines`, `argocd` | on demand |
| Cloud / ops | `aws`, `azure`, `gcp`, `observability` | on demand |
| Roles | `agents/frontend-dev`, `backend-dev`, `devops-dev`, `reviewer` | subagents (Claude, Copilot) |
| Path rules | `rules/*.md`: language, framework, testing, DevOps file rules | automatically when matching files are touched |

Why not one full-stack skill: skills load on demand by description, so a full-stack skill puts unrelated and conflicting patterns into context.
Why not just FE/BE/Ops: the patterns differ by framework and tool, not by layer. Shared rules go in `*-core`.
Why a language layer: Angular, React and NestJS share the same TypeScript rules, and FastAPI and Django share the same Python typing rules. Each framework skill says "builds on `typescript`/`python`" and adds only its own type specifics, such as Angular `strictTemplates`, Nest decorator metadata and `django-stubs`.

### Rules vs skills
- **Rule**: 10–25 lines of MUST/NEVER, loaded automatically for matching files, ends with "load skill X".
- **Skill**: full know-how and examples, loaded when the agent decides the task needs it.
- One source of truth: details live in the skill; the rule only enforces the hard limits.
- Framework rules are scoped to the folder where the framework was detected (e.g. `web/**/*.ts` = Angular, `api/**/*.ts` = NestJS), so monorepos don't mix patterns.

### Folder structure
- Repo level: skill `project-structure` (pnpm-workspace monorepo `apps/ packages/ contracts/ infra/ deploy/`, or separate repos; naming; tests in separate `test/`/`tests/` folders; lint-enforced import boundaries).
- Per stack: `skills/<stack>/references/structure.md` (Angular, React/Next.js, NestJS, FastAPI, Django, Terraform/OpenTofu, Kubernetes, Helm, Ansible, Argo CD, CI). Loaded only when needed; the path rules make it a MUST.
- Frontend: feature-based (`core/ shared/ features/`). Backend: feature modules, hexagonal (`domain/application/infrastructure/interface`) only for complex modules.

### Version pinning (skill `renovate`)
- Third-party images: exact tags (`node:24.24.0-slim`); never `latest` or major-only.
- Own images: semver only (`api:1.4.2`); dev/staging get `1.5.0-rc.1`, prod gets the tested rc retagged `1.5.0`; each tag pushed once (registry tag immutability).
- CI: pinned runner OS (`runs-on` / `vmImage: ubuntu-24.04`); actions at exact tags `@vX.Y.Z` (zizmor `unpinned-uses: ref-pin`); Azure tasks at full version.
- Runtimes exact (`.nvmrc`, `.python-version`) and equal to the image tags.
- Renovate PRs keep it all current: runtimes grouped, other minor/patch grouped, never automerged.

### Framework versions and UI states
- Stable APIs only (all stacks, `AGENTS.md`): newest stable API of the installed version; experimental/preview/beta/canary only after asking; no migration of working code unless asked.
- Angular: supported versions only (v21 LTS, v22). Older: the agent stops and proposes `ng update`. Skill `angular` has a v21/v22 table (e.g. resources and Signal Forms: experimental on v21, stable on v22).
- React: stable APIs per version (19.0 Actions, 19.2 `<Activity>`/`useEffectEvent`, 19.3 `<ViewTransition>`); Server vs Client Components decision table in skill `react`.
- Loading UI: skeleton everywhere, never a spinner (skill `frontend-core`). Refresh keeps data + `aria-busy`; submit = disabled button + "Saving…"; uploads = `<progress>`.
- Dependencies, native first (all stacks, `AGENTS.md`): stdlib, platform APIs, framework built-ins, existing packages; frontend runtime packages need the user's OK. "Built-in instead of package" tables in skills `typescript` + `frontend-core` (each entry Baseline widely available per web-features, Node 22+ per MDN compat data). React: react-hook-form/TanStack Query only if already installed (default: React 19 form actions + Zod, one fetch hook per resource).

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
| `.claude/rules/*.md` (`paths:`) | Claude Code path rules |
| `.github/instructions/*.instructions.md` (`applyTo:`) | Copilot path rules |
| `.agents/rules/*.md` (`trigger: glob`) | Antigravity path rules |
| `<folder>/AGENTS.md` (managed `rules` block) | Codex: nested rules per folder. The root block lists them, because Codex only reads AGENTS.md from the repo root down to its working folder |
| `AGENTS.md` (managed `global` block) | Codex, Antigravity, Copilot; Claude via `@AGENTS.md` in `CLAUDE.md` |

You can run it again safely: it rewrites only the managed blocks and the kit's own files, and removes kit skills, agents, rules and rules blocks that are no longer selected. Your own skills are not touched. Project-specific rules go outside the markers.

Separate repos (FE / BE / infra): run it in each repo.

### Terraform official skills
Our `terraform` skill holds the team baseline. Also install HashiCorp's official skills:
- Claude Code: `claude plugin marketplace add hashicorp/agent-skills`, then install the terraform plugin
- Others: `npx skills add hashicorp/agent-skills/plugins/terraform/skills/<skill>`

Requires Python 3.12+ (stdlib only). `sync.sh` is a wrapper for `sync.py`.

## Add a rule
`rules/<name>.md` with frontmatter `name`, `stack` (the stack that activates it), `scope` (`file` = globs as-is; `project` = prefixed with each detected project folder; `evidence` = prefixed with the folders where the files were found), `globs` (comma-separated), `description`. Keep the body short and end it with the skill to load.

## Add a stack
1. Add `skills/<name>/SKILL.md`. Its frontmatter `description` says what the skill does and when to use it.
2. Add `<name>` to `FE_STACKS`, `BE_STACKS` or `OPS_STACKS` and add a detection rule in `detect()` in `sync.py`.
3. Optional: add `rules/<name>.md`.

## Sources (checked 2026-12)
- Rule formats: [Copilot path instructions](https://docs.github.com/en/copilot/how-tos/configure-custom-instructions-in-your-ide/add-repository-instructions-in-your-ide), [Antigravity rules](https://antigravity.google/docs/rules), [Codex AGENTS.md](https://developers.openai.com/codex/guides/agents-md), Claude Code `.claude/rules` (Claude Code memory docs)
- Skill paths: [Copilot](https://docs.github.com/en/copilot/concepts/agents/about-agent-skills), [VS Code](https://code.visualstudio.com/docs/agents/reference/agent-skills-reference), [Codex](https://developers.openai.com/codex/skills), [Antigravity skills](https://antigravity.google/docs/skills), [Antigravity rules](https://antigravity.google/docs/rules)
- Angular: angular/angular `packages/core/resources/best-practices.md`; API stability from the `@publicApi`/`@developerPreview`/`@experimental` tags in the published 21.2.28 and 22.3.4 packages; [releases](https://angular.dev/reference/releases), [resource](https://angular.dev/guide/signals/resource), [defer](https://angular.dev/guide/templates/defer), [Signal Forms submit](https://angular.dev/guide/forms/signals/form-submission)
- React / Next.js: [React 19](https://react.dev/blog/2024/12/05/react-19), [19.2](https://react.dev/blog/2025/10/01/react-19-2), [19.3](https://react.dev/blog/2026/09/09/react-19-3), [use client / serializable props](https://react.dev/reference/rsc/use-client), [Next.js server and client components](https://nextjs.org/docs/app/getting-started/server-and-client-components), [Server Actions security](https://nextjs.org/docs/app/guides/server-actions), [loading.js](https://nextjs.org/docs/app/api-reference/file-conventions/loading)
- Dependencies: [web-features](https://github.com/web-platform-dx/web-features) Baseline data, [MDN browser-compat-data](https://github.com/mdn/browser-compat-data) (Node versions), [react.dev data fetching options](https://react.dev/reference/react/useEffect#what-are-good-alternatives-to-data-fetching-in-effects), [useActionState](https://react.dev/reference/react/useActionState), [set-state-in-effect](https://react.dev/reference/eslint-plugin-react-hooks/lints/set-state-in-effect), [Angular animations migration](https://angular.dev/guide/animations/migration), [Zod error formatting](https://zod.dev/error-formatting)
- Loading-state a11y: MDN [aria-busy](https://developer.mozilla.org/en-US/docs/Web/Accessibility/ARIA/Reference/Attributes/aria-busy), [prefers-reduced-motion](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/At-rules/@media/prefers-reduced-motion)
- typescript-eslint typed linting: [docs](https://typescript-eslint.io/getting-started/typed-linting)
- NestJS + Vitest/SWC: [recipe](https://docs.nestjs.com/recipes/swc)
- pnpm in Docker: [pnpm.io/docker](https://pnpm.io/docker)
- uv in Docker: [uv docs](https://docs.astral.sh/uv/guides/integration/docker/), [astral-sh/uv-docker-example](https://github.com/astral-sh/uv-docker-example)
- Terraform: [hashicorp/agent-skills](https://github.com/hashicorp/agent-skills)
- OpenTofu: [state encryption docs](https://opentofu.org/docs/language/state/encryption/)
- GitHub Actions: [secure use reference](https://docs.github.com/en/actions/reference/security/secure-use), [pull_request_target](https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target)
- GitLab CI: [ID token OIDC](https://docs.gitlab.com/ci/secrets/id_token_authentication/), [cloud services](https://docs.gitlab.com/ci/cloud_services/)
- Argo CD: [best practices](https://argo-cd.readthedocs.io/en/latest/user-guide/best_practices/)
- Pinning: [Renovate docs](https://docs.renovatebot.com/) (Docker, GitHub Actions, Azure Pipelines managers), [zizmor unpinned-uses](https://docs.zizmor.sh/audits/#unpinned-uses), [GitHub immutable releases](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases), [Ubuntu 26.04 runners](https://github.blog/changelog/2026-09-17-ubuntu-26-generally-available-and-latest-migration), [Azure task versions](https://learn.microsoft.com/en-us/azure/devops/pipelines/process/tasks), [Azure hosted images](https://learn.microsoft.com/en-us/azure/devops/pipelines/agents/hosted), [buildx imagetools create](https://github.com/docker/buildx/blob/master/docs/reference/buildx_imagetools_create.md)
- Community DevOps skill sets reviewed: Jeffallan/claude-skills, akin-ozer/cc-devops-skills, pedronauck/skills
