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

[[tool.importlinter.contracts]]
name = "Feature modules are independent"
type = "independence"
modules = ["app.modules.orders", "app.modules.customers", "app.modules.billing"]

[[tool.importlinter.contracts]]
name = "Hexagonal layers in orders"
type = "layers"
containers = ["app.modules.orders"]
layers = ["interface | infrastructure", "application", "domain"]
```
Cross-feature needs go through a public API (a service/port exposed by the owning module), events, or `shared`/`core` — never deep imports.

Django: set `root_package` to the package that holds the apps, list each app as a module in the `independence` contract, and layer `views -> services/selectors -> models` to match the django skill's `references/structure.md`.
