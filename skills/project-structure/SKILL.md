---
name: project-structure
description: Repository and folder layout decisions — pnpm-workspace monorepo vs separate repos, where apps, packages, contracts, infra, deploy and CI files go, naming conventions, separate test folders, and lint-enforced import boundaries (eslint-plugin-boundaries, import-linter). Use when creating a new repo/project/app/package, adding a top-level folder, moving code between folders, or when asked "where should this go".
---

# Project Structure

Per-stack folder layouts live in each stack skill's `references/structure.md` (angular, react, nestjs, fastapi, django, terraform, kubernetes, helm, ansible, argocd, github-actions). This skill covers the repository level and shared conventions.

## 1. Monorepo (pnpm workspaces)
```
repo/
  apps/
    web/                    # Angular or React app            (TS, pnpm)
    api/                    # NestJS service                  (TS, pnpm)
    orders-svc/             # FastAPI/Django service          (Python, own pyproject + uv.lock)
  packages/                 # shared TS libraries (pnpm workspace members)
    api-client/             # generated from contracts/, consumed by web
    ui/                     # shared UI components (only if 2+ FE apps)
    config/                 # shared eslint / tsconfig / prettier presets
  contracts/
    openapi/<service>.yaml  # API contracts (source of truth, see api-contract)
  infra/                    # Terraform/OpenTofu (see terraform references/structure.md)
  deploy/
    k8s/                    # Kustomize base + overlays
    charts/                 # Helm charts
    gitops/                 # Argo CD apps (or a separate config repo)
  ansible/                  # only if configuration management is used
  docs/adr/                 # architecture decision records
  scripts/                  # repo tooling (typed: TS or Python)
  .github/workflows/        # or .gitlab-ci.yml / azure-pipelines.yml + templates
  pnpm-workspace.yaml       # packages: ["apps/*", "packages/*"]  (TS projects only)
  package.json              # root scripts, packageManager: pnpm@x.y.z, devDeps for tooling only
  tsconfig.base.json        # shared strict+ compiler options; projects extend it
  eslint.config.mjs         # shared flat config incl. boundaries
  .editorconfig  .gitignore  .nvmrc  AGENTS.md  CLAUDE.md  README.md
```
Rules:
- `apps/*` are deployable and never import each other. `packages/*` never import from `apps/*`.
- Shared TS code goes to `packages/<name>` with its own `package.json` (`"name": "@repo/<name>"`), consumed via `"workspace:*"`. No relative imports across project roots (`../../api/src`).
- Python services are **independent uv projects** (own `pyproject.toml`, `uv.lock`, `.python-version`); not pnpm members. Shared Python code: publish as a package or vendor; do not path-import across services.
- Every app/package has the same script names: `build`, `dev`, `lint`, `typecheck`, `test`, `format` (Python: same names in a `Makefile`/`justfile` or documented `uv run` commands).
- Root scripts run across the workspace: `pnpm -r --filter ./apps/web... build`, `pnpm -r test`.
- One Dockerfile per deployable app, at `apps/<app>/Dockerfile`; build context = repo root when the app depends on `packages/*` (use `pnpm deploy --filter`).

## 2. Separate repos
Same inner layout per repo:
```
frontend repo:  src/ test/ public/ Dockerfile .github/ package.json ...
backend repo:   src/ (or app/) test(s)/ contracts/openapi.yaml Dockerfile migrations/ ...
infra repo:     modules/ envs/ (Terraform) + .github/
gitops repo:    Argo CD layout (see argocd references/structure.md)
```
The backend repo owns the contract; the frontend pins a version of it.

## 3. Naming
- Folders and files: `kebab-case` (TS, Angular, YAML, Terraform modules); Python modules/packages: `snake_case`.
- One main export per file; file name = exported symbol in kebab-case (`order-list.tsx` -> `OrderList`, Angular `order-list.ts` -> `OrderList`).
- No generic dumping grounds: no `utils/`, `helpers/`, `common/`, `misc/` at feature level unless scoped (`shared/utils/date.ts`, one concern per file).
- Organize by **feature/domain**, not by technical type (no top-level `components/`, `services/`, `models/` folders spanning all features).
- Barrel files (`index.ts`): only as a package/feature public API; never re-export everything in deep folders.

## 4. Tests (separate folders everywhere)
- TS: `test/unit/` mirrors `src/` (`src/app/features/orders/data/orders-api.ts` -> `test/unit/app/features/orders/data/orders-api.spec.ts`), `test/integration/`, `test/e2e/`. Configure the runner `include` and a `tsconfig.spec.json` for `test/**`.
- Python: `tests/unit/` mirrors the package, `tests/integration/`, `tests/e2e/`, shared fixtures in `tests/conftest.py`.
- Test helpers/factories: `test/support/` (TS), `tests/factories/` (Python). Production code never imports from test folders.

## 5. Import boundaries (lint-enforced)
TS — `eslint-plugin-boundaries` (current rule `boundaries/dependencies`; older versions use `boundaries/element-types` — check the installed version):
```js
// eslint.config.mjs (excerpt) — Angular paths shown. React: app = 'src/app/**', feature = 'src/features/*',
// shared = 'src/{components,hooks,lib,utils,types,config}/**'. Verify option names against the installed plugin version.
import boundaries from 'eslint-plugin-boundaries';
export default [{
  files: ['src/**/*.ts', 'src/**/*.tsx'],
  plugins: { boundaries },
  settings: {
    'boundaries/elements': [
      { type: 'app',     pattern: 'src/app/*' , mode: 'file' },
      { type: 'core',    pattern: 'src/app/core/**' },
      { type: 'shared',  pattern: 'src/app/shared/**' },
      { type: 'feature', pattern: 'src/app/features/*', capture: ['feature'] },
    ],
  },
  rules: {
    'boundaries/dependencies': ['error', {
      default: 'disallow',
      policies: [
        { from: { element: { type: 'app' } },     allow: { to: { element: { type: ['core', 'shared', 'feature'] } } } },
        { from: { element: { type: 'feature' } }, allow: { to: [
            { element: { type: ['core', 'shared'] } },
            { element: { type: 'feature', captured: { feature: '{{ from.element.captured.feature }}' } } } ] } },
        { from: { element: { type: 'core' } },    allow: { to: { element: { type: 'shared' } } } },
        { from: { element: { type: 'shared' } },  allow: { to: { element: { type: 'shared' } } } },
      ],
    }],
  },
}];
```
Use the same mechanism for hexagonal layers (`domain` <- `application` <- `infrastructure`/`interface`).

Python — `import-linter` in `pyproject.toml`, run in CI (`uv run lint-imports`):
```toml
[tool.importlinter]
root_package = "app"

[[tool.importlinter.contracts]]
name = "Feature modules are independent"
type = "independence"
modules = ["app.orders", "app.customers", "app.billing"]

[[tool.importlinter.contracts]]
name = "Hexagonal layers in orders"
type = "layers"
containers = ["app.orders"]
layers = ["interface | infrastructure", "application", "domain"]
```
Cross-feature needs go through a public API (a service/port exposed by the owning module), events, or `shared`/`core` — never deep imports.

## 6. When adding something new — decision order
1. Belongs to one feature/domain? -> inside that feature folder.
2. Used by 2+ features in one app? -> `shared/` (UI, pure utils) or `core/` (app-wide singletons).
3. Used by 2+ apps? -> `packages/<name>` (TS) / a published package (Python).
4. Deploy/infra? -> `infra/`, `deploy/`, CI folder per the DevOps skills.
Ask the user before creating a new top-level folder.
