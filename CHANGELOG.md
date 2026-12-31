# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versions: [SemVer](https://semver.org/). Installed projects record the kit version in `.agents/agent-skills-kit.json`.

## [Unreleased]

### Fixed
- Agents skipped `backend-core` when adding endpoints: `AGENTS.md` now names the layer skills.
### Changed
- Auto-detection adds `docker`, `docker-compose` and `github-actions` to frontend and backend repos (with `devops-core`, `devsecops`, `renovate`, `devops-dev`).

### Added
- `guardrails` Claude Code plugin: the guard and lint hooks without `sync.py`.
- Spec template for features whose behaviour is not written down (`dev-workflow`).

## [0.7.0] - 2026-12-30

### Added
- MIT license.

### Changed
- Skills, rules, agents and `AGENTS.md` reworked from the panel review (issues #8-#14): existing project conventions win over kit defaults, tests are never weakened, "done" needs command output; long material moved to `references/`.
- Guard also asks before `buildx imagetools create`, `gh release` writes, `gh run rerun` and `aks get-credentials --admin`.
- Evals: more cases and fixtures; a case can declare `verify` commands the runner executes.
- Guard asks before more secret and token prints, `bq` and Argo CD `appset`/`proj` writes, `kubectl exec/cp/debug`, `helm test`, `terraform init -migrate-state`, tag pushes and `glab ci run`. It no longer asks for `az ... what-if` or `az bicep build/lint`.

### Fixed
- Import-linter contracts forbade the service calls the backend layouts require, and blocked adapter wiring.
- Django hexagonal apps: models and admin are discoverable.
- Ruff `TC` rules removed (they break Pydantic/FastAPI/SQLAlchemy at runtime).
- GitLab deploy jobs could be auto-cancelled; Ansible vault file was silently ignored; OpenTofu inherited a Terraform version pin; self-review missed committed changes.

## [0.6.0] - 2026-12-29

### Added
- Readable-code rules in `dev-workflow`, a readability item in `kit-review`, "Review order" in the PR template.
- ESLint and ruff complexity/size limits for new projects (`typescript`, `python`).
- `npx skills` install commands and skill groups (`.claude-plugin/marketplace.json`).

### Fixed
- `docker-compose` example was invalid YAML.
- Behaviour evals: safe infra fixture, guard cases, new cases, corrected checks.
- Freshness workflow closes its issue when facts are current, and fails on a script crash instead of overwriting the issue.
- `backend-core` and `dev-workflow` were invisible to `npx skills` (invalid YAML frontmatter).

## [0.5.0] - 2026-12-29

### Added
- Guard asks before secret reads, `terraform`/`tofu` `test` and `refresh`, ad-hoc `ansible`, `ansible-pull`, database migrations.
- Security sections in `backend-core` and `frontend-core`; React/Next patched-version floor.
- Eval cases for django, terraform, database, api-contract; freshness facts for NestJS and FastAPI.

### Changed
- **Breaking:** skill `code-review` renamed to `kit-review` (name clash with the built-in `/code-review`).
- Third-party GitHub Actions pinned by commit SHA; `actions/*` stay on exact tags.
- Helm 4 primary, NestJS 12, Django 6.x, AWS provider 6, Python 3.14 for new projects.
- `opentofu` also installs the `terraform` skill and rule.
- Long examples moved to `references/`.

### Fixed
- Guard bypasses (flags before the verb, shell wrappers, `ssh`, `docker-compose`, others).
- `checkov` gate passing with findings; GitLab tag pipelines never created; Azure dev deploy unconditioned; Postgres 18+ volume path; Ansible role/group_vars paths; subagent commands and review diff scope.

## [0.4.0] - 2026-12-19

### Added
- Guardrails for all four tools: `guard.py` (deny force push, `--no-verify`, `rm -rf /`, `curl | sh`; ask before infra changes, cloud CLI writes, new frontend runtime packages) and `check.py` (lint/format the edited file, report back to the agent). Installed as Claude Code, Copilot, Codex and Antigravity hooks, plus Claude permission rules and Codex prompt rules. `--no-hooks` to skip.
- Per-agent tool limits (reviewer cannot edit in Claude Code, Copilot, Antigravity); Antigravity subagents and Codex custom agents.
- Skills: `dev-workflow`, `debugging`, `testing`, `database`.
- Node and Python "standard library before packages" tables; TypeScript version guidance (TS 7 vs framework peer ranges).
- Orchestrator plan file (`.agents/plans/`), approval gate before phases, delegates must show command output.
- Kit CI: pytest (guard, check, sync end to end, freshness, evals), code-example checker (tsc, ngc, typescript-eslint, ruff, mypy), skill linter, actionlint, zizmor, lychee; Renovate config.
- Weekly freshness check against endoflife.date, npm, PyPI, GitHub (`scripts/facts.json`).
- Behaviour evals (`scripts/run_evals.py`, `evals/`) for Claude Code and Codex.
- Install manifest `.agents/agent-skills-kit.json` with kit version and stacks.

### Changed
- React: 19+ only (older: stop and propose the upgrade). Page, filter and sort changes show the skeleton.
- `code-review`: review process (intent, risk first, run the tests, verify findings).

### Fixed
- `typescript` skill used deprecated `z.string().url()` (Zod 4: `z.url()`); `django` example failed `mypy --strict` (`dict` without type arguments). Both found by the new example checker.
- Stale example pins: `redis:7.4.1` -> `7.4.12`, `pnpm@12.29.0` -> `12.30.1`.

## Earlier
- `feat(deps)`: prefer built-ins over new packages.
- `feat(frontend)`: skeleton loading, RSC guide, stable-API policy; `fix(sync)`: idempotent root AGENTS.md block.
- `feat(devops)`: exact version pinning and Renovate skill.
- `feat(structure)`: folder layout references and `project-structure`.
- `feat(rules)`: path-scoped rules for all agents.
- `feat(skills)`: TypeScript and Python language layer.
- Initial multi-agent skills kit with orchestrator.
