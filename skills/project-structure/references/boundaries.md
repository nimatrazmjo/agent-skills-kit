# Import boundaries (lint-enforced)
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

# Modules call each other through services; their internals are private. One contract per owning module.
[[tool.importlinter.contracts]]
name = "customers internals are private"
type = "forbidden"
source_modules = ["app.modules.orders", "app.modules.billing"]
forbidden_modules = ["app.modules.customers.models", "app.modules.customers.repository"]
allow_indirect_imports = true   # calling customers.service, which uses its repository, is fine

[[tool.importlinter.contracts]]
name = "orders internals are private"
type = "forbidden"
source_modules = ["app.modules.customers", "app.modules.billing"]
forbidden_modules = ["app.modules.orders.domain", "app.modules.orders.infrastructure", "app.modules.orders.interface"]
allow_indirect_imports = true

[[tool.importlinter.contracts]]
name = "Hexagonal layers in orders"
type = "layers"
containers = ["app.modules.orders"]
layers = ["interface", "infrastructure", "application", "domain"]   # interface wires the adapters
```
After setup, add one forbidden import on purpose and confirm the lint fails, then remove it: a contract that matches nothing passes silently.

Cross-feature needs go through a public API (a service/port exposed by the owning module), events, or `shared`/`core` — never deep imports.

Django: set `root_package` to the package that holds the apps, add one `forbidden` contract per app for its `models` / `infrastructure` (cross-app foreign keys use the string form `"customers.Customer"`), and layer `views -> services/selectors -> models` to match the django skill's `references/structure.md`.
