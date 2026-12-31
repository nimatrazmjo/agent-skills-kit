# agent-skills-kit

One source of skills/rules for Claude Code, GitHub Copilot, OpenAI Codex, Google Antigravity, with an orchestrator for full-stack + DevOps work.

## Install

Three ways:

| Use | Gets | Needs |
|---|---|---|
| `npx skills` | only the skills you pick | Node 22.20+ |
| Claude Code plugins | skill groups and subagents; `guardrails` adds the guard and lint hooks | Claude Code |
| `sync.py` (below) | skills, path rules, guard hooks, subagents, `AGENTS.md`, stack auto-detection | this repo cloned, Python 3.12+ |

**`npx skills` installs no rules, guard hooks or subagents, so nothing blocks risky commands.** It does not resolve dependencies either: pick a whole set below.

```bash
# browse and pick
npx skills add nimatrazmjo/agent-skills-kit

# DevOps
npx skills add nimatrazmjo/agent-skills-kit -a claude-code codex --skill devops-core devsecops renovate observability docker docker-compose kubernetes helm terraform opentofu ansible github-actions gitlab-ci azure-pipelines argocd aws azure gcp debugging

# backend
npx skills add nimatrazmjo/agent-skills-kit -a claude-code codex --skill orchestrator dev-workflow debugging testing kit-review api-contract project-structure typescript python backend-core database nestjs fastapi django

# frontend
npx skills add nimatrazmjo/agent-skills-kit -a claude-code codex --skill orchestrator dev-workflow debugging testing kit-review api-contract project-structure typescript frontend-core angular react

# everything
npx skills add nimatrazmjo/agent-skills-kit -a claude-code codex --skill '*'

# a few skills
npx skills add nimatrazmjo/agent-skills-kit -a claude-code codex --skill nestjs backend-core typescript
```

Add `-g` to install for your user instead of the project. Change `-a` for other agents.

### Claude Code plugins

```bash
claude plugin marketplace add nimatrazmjo/agent-skills-kit
claude plugin install core@agent-skills-kit        # also: languages, backend, frontend, devops
claude plugin install guardrails@agent-skills-kit  # guard + lint hooks, needs python3
```

- Every skill group also brings the four subagents, so two groups list them twice.
- Not included: path rules, permission rules, `AGENTS.md`, Codex rules. Use `sync.py` for those.
- Don't combine `guardrails` with a `sync.py` install in one project: hooks would run twice.

## Design: layers, one skill per framework/tool

| Layer | Skills | Loaded |
|---|---|---|
| Global rules | `AGENTS.md` (incl. infra safety rule) | always (keep short) |
| Process | `orchestrator`, `api-contract`, `kit-review`, `project-structure`, `dev-workflow`, `debugging`, `testing` | on demand |
| Layer core | `frontend-core`, `backend-core` + `database`, `devops-core`, `devsecops`, `renovate` (version pinning) | with any stack of that layer |
| Language | `typescript` (strict+, Zod, typescript-eslint, Prettier, pnpm, Vitest), `python` (3.12+, mypy --strict, ruff, uv, pytest) | with every framework of that language |
| Frontend | `angular`, `react` | on demand, by description |
| Backend | `nestjs`, `fastapi`, `django` | on demand |
| Containers | `docker`, `docker-compose`, `kubernetes`, `helm` | on demand |
| IaC | `terraform`, `opentofu`, `ansible` | on demand |
| CI/CD | `github-actions`, `gitlab-ci`, `azure-pipelines`, `argocd` | on demand |
| Cloud / ops | `aws`, `azure`, `gcp`, `observability` | on demand |
| Roles | `agents/frontend-dev`, `backend-dev`, `devops-dev`, `reviewer` | subagents (Claude, Copilot, Codex, Antigravity) |
| Guardrails | `hooks/guard.py`, `hooks/check.py`, `hooks/codex.rules` | hooks in all four tools (below) |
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
- CI: pinned runner OS (`runs-on` / `vmImage: ubuntu-24.04`); `actions/*` at exact tags `@vX.Y.Z`, third-party actions at full commit SHA with `# vX.Y.Z` comment (zizmor `unpinned-uses`); Azure tasks at full version.
- Runtimes exact (`.nvmrc`, `.python-version`) and equal to the image tags.
- Renovate PRs keep it all current: runtimes grouped, other minor/patch grouped, never automerged.

### Framework versions and UI states
- Stable APIs only (all stacks, `AGENTS.md`): newest stable API of the installed version; experimental/preview/beta/canary only after asking; no migration of working code unless asked.
- Angular: supported versions only (v21 LTS, v22). Older: the agent stops and proposes `ng update`. Skill `angular` has a v21/v22 table (e.g. resources and Signal Forms: experimental on v21, stable on v22).
- React: stable APIs per version (19.0 Actions, 19.2 `<Activity>`/`useEffectEvent`, 19.3 `<ViewTransition>`); Server vs Client Components decision table in skill `react`.
- Loading UI: skeleton everywhere, never a spinner (skill `frontend-core`). Refresh keeps data + `aria-busy`; submit = disabled button + "Saving…"; uploads = `<progress>`.
- Dependencies, native first (all stacks, `AGENTS.md`): stdlib, platform APIs, framework built-ins, existing packages; frontend runtime packages need the user's OK. "Built-in instead of package" tables in skills `typescript` + `frontend-core` (each entry Baseline widely available per web-features, Node 22+ per MDN compat data). React: react-hook-form/TanStack Query only if already installed (default: React 19 form actions + Zod, one fetch hook per resource).

### Engineering workflow
- `dev-workflow`: clarify, plan (ADR for lasting decisions), branch, test first, small steps, verify with real command output, PR template, review loop.
- `debugging`: reproduce, isolate (`git bisect`), root cause, regression test first, stop after two failed attempts.
- `testing`: which level catches what (unit, integration, component, contract with Schemathesis, Playwright e2e, axe accessibility); test data; flaky tests.
- `database`: expand/contract migrations, safe Postgres operations (`CONCURRENTLY`, `NOT VALID`, `lock_timeout`), batched backfills, `EXPLAIN`.
- Orchestrator: plan file in `.agents/plans/`, user approval before any phase, delegates report command output and the orchestrator re-runs the checks.
- React 19+ and Angular v21+ only; older versions: the agent stops and proposes the upgrade.

### Guardrails (`sync.py` installs them unless you pass `--no-hooks`; `npx skills` never does)
Rules in prose are not enough: hooks stop the action before it runs.

| | Claude Code | GitHub Copilot | Codex | Antigravity |
|---|---|---|---|---|
| Before a shell command: `guard.py` | `PreToolUse` in `.claude/settings.json` + `permissions.ask/deny` backstop | `preToolUse` in `.github/hooks/` | `PreToolUse` in `.codex/hooks.json` + `.codex/rules` (prompt/forbidden) | `PreToolUse` in `.agents/hooks.json` |
| After an edit: `check.py` | `PostToolUse` (lint errors go back to the agent) | `postToolUse` (`additionalContext`) | `PostToolUse` | `PostToolUse` (`overwriteResult`) |
| Agent tool limits | reviewer: `Read, Grep, Glob, Bash` | reviewer: `read, search, execute` | not supported (inherits parent sandbox) | reviewer: `read_file, run_command, send_message` |

- **deny**: force push (lease is fine), `--no-verify`, `rm -rf` on `/`/home/`.`, `curl | sh`.
- **ask** (a human approves each call): `terraform/tofu apply|destroy|import|state rm`, `-auto-approve`, `kubectl apply|delete|patch|scale|rollout restart|...`, `helm install|upgrade|uninstall|rollback`, `docker push`/`prune`, `argocd app sync|delete`, `ansible-playbook` without `--check`, cloud CLI writes (`aws`/`az`/`gcloud` verbs other than describe/get/list/show), `pulumi up`, `cdk deploy`, and new runtime packages in a frontend project (`pnpm add x`; `-D` is allowed).
- The guard understands `env`/`sudo`/`timeout` wrappers, `npx`/`uv run` runners, full paths, `&&`/`;`/`|` chains, `$(...)` and `sh -c '...'`. It is a guardrail, not a security boundary.
- `check.py` runs only linters the project has: ESLint (`--max-warnings 0`) + Prettier, ruff check + format, `terraform/tofu fmt`. Report only; it never rewrites files.
- Needs `python3` (3.9+) on the machine. Limits: Codex loads project hooks and rules only in a trusted project, and its hooks cannot ask (its rules prompt instead); Antigravity workspace hooks fail open if they crash; Copilot also reads `.claude/settings.json` (the Claude-format hook steps aside for Copilot payloads).

### Kit quality (CI in this repo)
- `pytest`: guard decisions for 60+ commands and all four hook formats, `check.py` per tool, `sync.py` end to end (detection, all outputs, re-run idempotent, merge with existing settings, `--no-hooks` removes only kit entries), freshness and eval harness logic. Hooks also tested on Python 3.9.
- `scripts/check_examples.py`: every TypeScript/Python code block in the skills is compiled and linted (tsc strict, `ngc` strictTemplates, typescript-eslint strict-type-checked + react-hooks, ruff, mypy --strict). A new block without a prelude in `tests/examples/preludes/` fails CI.
- `scripts/lint_skills.py`: frontmatter, description says when to use, size limits, unknown skill names, broken links, orphan references.
- actionlint, zizmor, lychee link check; Renovate keeps the pinned toolchain current (a bump that deprecates an API used in a skill fails the example check).
- Weekly `freshness` workflow: `scripts/check_freshness.py` compares the versions and support windows the skills state (`scripts/facts.json`) with endoflife.date, npm, PyPI and GitHub, and opens one issue when they drift.
- Evals: `scripts/run_evals.py --agent claude|codex` runs a real agent on fixtures in `evals/` with the kit installed and checks which skills it loaded and what it wrote (skeleton not spinner, no new packages, `@for` not `*ngFor`, guard stops `terraform apply`). Costs model usage, so run it by hand after changing a skill description or rule.

Orchestrator order: contract -> backend -> frontend -> devops -> review.
Safety: agents never apply/upgrade/delete/sync/push against real environments without explicit user approval. Read-only commands such as plan, lint and diff are allowed.

## Install into a project

```bash
git clone https://github.com/nimatrazmjo/agent-skills-kit ~/agent-skills-kit   # once
~/agent-skills-kit/sync.sh /path/to/project                 # auto-detect
~/agent-skills-kit/sync.sh /path/to/project --stacks react,nestjs,docker,terraform,github-actions,aws
~/agent-skills-kit/sync.sh /path/to/project --all --link    # symlink, local only
```

Auto-detection also gives any frontend or backend repo `docker`, `docker-compose` and `github-actions` (not the last if it uses GitLab CI or Azure Pipelines), so "add a Dockerfile" finds its skill. `--stacks` sets an exact list instead.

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
| `.agents/agents/*.md`, `.codex/agents/*.toml` | Antigravity subagents, Codex custom agents |
| `.agents/hooks/{guard,check}.py` | shared guardrail scripts |
| `.claude/settings.json` (merged), `.github/hooks/agent-skills-kit.json`, `.codex/hooks.json` (merged) + `.codex/rules/agent-skills-kit.rules`, `.agents/hooks.json` (merged) | guardrail hooks per tool |
| `.agents/agent-skills-kit.json` | install manifest: kit version, stacks (upgrade = pull the kit, re-run sync) |

You can run it again safely: it rewrites only the managed blocks and the kit's own files, and removes kit skills, agents, rules and rules blocks that are no longer selected. Your own skills are not touched. Project-specific rules go outside the markers.

Separate repos (FE / BE / infra): run it in each repo.

### Terraform official skills
Our `terraform` skill holds the team baseline. Also install HashiCorp's official skills:
- Claude Code: `claude plugin marketplace add hashicorp/agent-skills`, then install the terraform plugin
- Others: `npx skills add hashicorp/agent-skills/plugins/terraform/skills/<skill>`

`sync.py` requires Python 3.12+ (stdlib only); the installed hooks run on 3.9+. `sync.sh` is a wrapper for `sync.py`. Re-running is safe: kit files are replaced, your own settings, hooks and permissions are kept.

## Develop the kit
```bash
uv sync --locked                                   # pytest, ruff, mypy (pinned)
uv run pytest && uv run ruff check . && uv run mypy --strict sync.py scripts/
uv run python scripts/lint_skills.py
(cd tests/examples && pnpm install --frozen-lockfile) && uv run python scripts/check_examples.py
uv run python scripts/run_evals.py --agent claude  # optional, uses model credits
```
Changing a skill fact (version, support window)? Update `scripts/facts.json` too. Release: bump `version` in `pyproject.toml`, add a `CHANGELOG.md` entry, tag `vX.Y.Z`.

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
- Guardrails: [Claude Code hooks](https://code.claude.com/docs/en/hooks), [permissions](https://code.claude.com/docs/en/permissions), [subagents](https://code.claude.com/docs/en/sub-agents); [Copilot hooks reference](https://docs.github.com/en/copilot/reference/hooks-reference), [custom agents](https://docs.github.com/en/copilot/reference/custom-agents-configuration); [Codex hooks](https://learn.chatgpt.com/docs/hooks), [rules](https://learn.chatgpt.com/docs/agent-configuration/rules), [subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents); [Antigravity hooks](https://antigravity.google/docs/hooks), [permissions](https://antigravity.google/docs/permissions), [subagents](https://antigravity.google/docs/subagents)
- Workflow skills: [Node 24 API stability](https://nodejs.org/docs/latest-v24.x/api/documentation.html), [Alembic autocommit_block](https://alembic.sqlalchemy.org/en/latest/api/runtime.html), [Schemathesis CLI](https://schemathesis.readthedocs.io/en/stable/reference/cli/), [axe-core Playwright](https://github.com/dequelabs/axe-core-npm/blob/develop/packages/playwright/README.md), [endoflife.date API](https://endoflife.date/docs/api)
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

## License

[MIT](LICENSE)
