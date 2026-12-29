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
    'import/resolver': { typescript: { alwaysTryTypes: true } }, // without it TS imports are not checked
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
Needs dev dependency `eslint-import-resolver-typescript`: the default resolver does not resolve `.ts` imports or path aliases, so violations pass silently. After setup, add one forbidden import on purpose, confirm lint fails, remove it.

NestJS (matches the nestjs skill's `references/structure.md`: simple and hexagonal modules):
```js
// eslint.config.mjs (excerpt)
import tseslint from 'typescript-eslint';
import boundaries from 'eslint-plugin-boundaries';
const own = { module: '{{ from.element.captured.module }}' };
const layer = (...type) => ({ element: { type, captured: own } });
// other modules: their module file, service and ports only
const publicApi = [
  { element: { type: 'module', fileInternalPath: '*.{module,service}.ts' } },
  { element: { type: 'application', fileInternalPath: 'ports/**' } },
];
const shared = { element: { type: 'shared' } };
export default [{
  files: ['src/**/*.ts'],
  languageOptions: { parser: tseslint.parser },
  plugins: { boundaries },
  settings: {
    'import/resolver': { typescript: { alwaysTryTypes: true } },
    'boundaries/elements': [
      ...['domain', 'application', 'infrastructure', 'interface'].map((type) => (
        { type, pattern: `src/modules/*/${type}`, capture: ['module'] })),
      { type: 'module', pattern: 'src/modules/*', capture: ['module'] },
      { type: 'shared', pattern: 'src/{common,config,database}' },
    ],
  },
  rules: {
    'boundaries/dependencies': ['error', {
      default: 'disallow',
      policies: [
        { from: { element: { type: 'module' } },         allow: { to: [layer('module', 'domain', 'application', 'infrastructure', 'interface'), shared, ...publicApi] } },
        { from: { element: { type: 'domain' } },         allow: { to: layer('domain') } },
        { from: { element: { type: 'application' } },    allow: { to: [layer('domain', 'application'), ...publicApi] } },
        { from: { element: { type: 'infrastructure' } }, allow: { to: [layer('domain', 'application', 'infrastructure'), shared, ...publicApi] } },
        { from: { element: { type: 'interface' } },      allow: { to: [layer('application', 'interface'), shared] } },
        { from: shared,                                  allow: { to: shared } },
      ],
    }],
  },
}, {
  files: ['src/modules/*/domain/**/*.ts'],
  rules: { 'no-restricted-imports': ['error', { patterns: ['@nestjs/*', '@prisma/*', 'typeorm', 'class-validator'] }] },
}];
```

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
