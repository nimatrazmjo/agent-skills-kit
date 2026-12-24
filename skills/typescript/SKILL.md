---
name: typescript
description: TypeScript language rules for every TS project (Angular, React, NestJS, libraries, scripts) — strict+ tsconfig, no any and no unsafe casts, type design (unions, narrowing, branded types, satisfies), Zod at runtime boundaries, typescript-eslint strictTypeChecked + Prettier, pnpm, Vitest. Use whenever writing, changing, or reviewing .ts/.tsx code or tsconfig/eslint config. Framework skills (angular, react, nestjs) build on this.
---

# TypeScript (strict+)

TypeScript only. No new `.js`/`.jsx` source files (config files that tools require in JS are fine).

TypeScript version: use the one the project pins. When adding or upgrading it, pick the newest version that every peer range allows: in 2026-12 TypeScript 7.1 (native compiler) is `latest`, but Angular 22 and typescript-eslint 8 require `>=6.0 <6.1`; check `npm view <pkg> peerDependencies` before changing it.

## tsconfig (minimum)
```jsonc
{
  "compilerOptions": {
    "strict": true,
    "noUncheckedIndexedAccess": true,
    "exactOptionalPropertyTypes": true,
    "noImplicitOverride": true,
    "noImplicitReturns": true,
    "noFallthroughCasesInSwitch": true,
    "noPropertyAccessFromIndexSignature": true,
    "useUnknownInCatchVariables": true,
    "forceConsistentCasingInFileNames": true,
    "isolatedModules": true,
    "verbatimModuleSyntax": true,
    "skipLibCheck": true
  }
}
```
- Never loosen these to make code compile. If a framework needs an exception (e.g. NestJS `emitDecoratorMetadata`, Angular CLI defaults), add it, don't remove strict flags.
- Existing loose project: tighten one flag at a time in a separate change; ask the user before a large migration.

## Type rules
- **No `any`** (explicit or implicit). Unknown data is `unknown`, then narrowed or parsed.
- **No `as` casts** except: `as const`, and right after runtime validation at a boundary. No non-null `!` except framework-required definite assignment (Nest DTO fields, Angular `viewChild.required` alternatives) — prefer real checks.
- No `@ts-ignore`; `@ts-expect-error` only with a reason comment and only in tests.
- Prefer `type` aliases for unions/compositions, `interface` for extendable object contracts; be consistent per project.
- Model states with **discriminated unions**, not optional-flag soup:
  `type Load<T> = { status: 'idle' } | { status: 'loading' } | { status: 'ok'; data: T } | { status: 'error'; error: Error }`
- Exhaustive `switch` with `const _exhaustive: never = x;` in `default`.
- `satisfies` to check object literals without widening; `as const` for literal tuples/config.
- Branded types for IDs/units when mixing is a risk: `type OrderId = string & { readonly __brand: 'OrderId' }`.
- `readonly` arrays/props for data you don't mutate. Immutable updates.
- Explicit return types on exported functions and public methods.
- `import type` for type-only imports (required by `verbatimModuleSyntax`).
- Errors: `catch (e: unknown)` and narrow (`e instanceof Error`). Never throw strings.
- Enums: prefer string-literal unions or `as const` objects over `enum`.
- Async: no floating promises; `await` or explicitly `void` with a reason.

## Runtime boundaries -> Zod
Types disappear at runtime. Validate with **Zod** at every untrusted boundary, then use the inferred type:
- API responses in the FE (when not fully trusted), `JSON.parse`, `localStorage`, URL/query params, env vars, messages/events, file input.
```ts
const Env = z.object({ API_URL: z.url(), PORT: z.coerce.number().int().default(3000) });
export const env = Env.parse(process.env);
export type Env = z.infer<typeof Env>;
```
- Prefer one schema as source of truth (`z.infer`), not a hand-written type + a separate schema.
- NestJS request DTOs use class-validator (see `nestjs`); Zod there is for env/config and external payloads.

## Lint and format
- ESLint flat config + **typescript-eslint `strictTypeChecked`** (+ `stylisticTypeChecked`) with typed linting:
```js
// eslint.config.mjs
import js from '@eslint/js';
import tseslint from 'typescript-eslint';
export default tseslint.config(
  js.configs.recommended,
  ...tseslint.configs.strictTypeChecked,
  ...tseslint.configs.stylisticTypeChecked,
  { languageOptions: { parserOptions: { projectService: true, tsconfigRootDir: import.meta.dirname } } },
  { files: ['**/*.js', '**/*.mjs'], ...tseslint.configs.disableTypeChecked },
);
```
- Add framework plugins: angular-eslint (Angular), `eslint-plugin-react-hooks` + `eslint-plugin-jsx-a11y` (React).
- **Prettier** for formatting; `eslint-config-prettier` last so ESLint doesn't fight Prettier.
- No rule disables without a reason comment (`// eslint-disable-next-line rule -- reason`).

## Tooling
- **pnpm**: `pnpm install --frozen-lockfile` in CI; commit `pnpm-lock.yaml`; pin with `"packageManager": "pnpm@x.y.z"` in package.json; workspaces via `pnpm-workspace.yaml` in monorepos.
- Exact Node version in `.nvmrc` (`24.24.0`, never `24` or `lts/*`), the same as the Docker `node:<x.y.z>` tag and CI (`node-version-file: .nvmrc`); `engines.node` must allow it. Renovate updates them together.
- **Vitest** for tests (Angular follows its configured builder). Tests in `test/unit|integration|e2e` (not co-located); set the runner `include` and `tsconfig.spec.json` accordingly.
- Import boundaries enforced with `eslint-plugin-boundaries` (see skill `project-structure`). Type-level tests with `expectTypeOf` where types are the API.
- Scripts expected in package.json: `typecheck` (`tsc --noEmit`), `lint`, `format`, `test`, `build`. Run all before "done".

## Built-ins before packages (team policy)
Check this table (and `frontend-core` for HTML/CSS) before adding a package. If the project already has a package for the job, keep using it; never add a second one. Frontend runtime packages: ask first.
A built-in counts if it is Baseline widely available (web-features / MDN) or inside the project's browserslist; on Node, if the `.nvmrc` version has it (every row: Node 22+).

| Need | Built-in | Instead of |
|---|---|---|
| Format dates, numbers, currency, relative time, lists | `Intl.DateTimeFormat`, `Intl.NumberFormat`, `Intl.RelativeTimeFormat`, `Intl.ListFormat`, `Intl.PluralRules` | moment, numeral; dayjs/date-fns just for formatting |
| HTTP | `fetch` + `AbortController`, `AbortSignal.timeout()` (Angular: `HttpClient`) | axios, superagent |
| IDs | `crypto.randomUUID()` (browser: HTTPS/localhost only) | uuid, nanoid |
| Deep copy | `structuredClone()` | lodash `cloneDeep` |
| Collections | `at`, `findLast`, `toSorted`/`toReversed`/`toSpliced`/`with`, `flat`/`flatMap`, `Object.groupBy`/`Map.groupBy`, `Object.hasOwn`, Set `union`/`intersection`/`difference` | lodash, underscore |
| URLs, query strings | `URL`, `URLSearchParams`, `URL.canParse()` | qs, query-string, url-parse |
| Strings | `replaceAll`, `Intl.Segmenter` (graphemes, words) | lodash string helpers, grapheme-splitter |
| Deferred promise | `Promise.withResolvers()` | p-defer |

### Node (backend, scripts, tooling; team Node 24, checked against the Node 24 docs)
| Need | Built-in (stable since) | Instead of |
|---|---|---|
| Load `.env` locally | `node --env-file=.env` / `process.loadEnvFile()` (24.10) | dotenv |
| Restart on change | `node --watch` (22.0) | nodemon |
| Small CLI flags | `util.parseArgs` | yargs, commander (keep them for large CLIs already using them) |
| Colored terminal text | `util.styleText` (22.13) | chalk, kleur |
| Find files | `fs.glob` / `fsPromises.glob` (24.0) | glob, fast-glob |
| Copy / delete trees | `fsPromises.cp(src, dst, { recursive: true })` (22.3), `fsPromises.rm(p, { recursive: true, force: true })` | fs-extra, rimraf, ncp |
| Hashing, random tokens | `node:crypto` (`createHash`, `randomBytes`, `randomUUID`) | md5, uuid |
Not stable in Node 24 (ask first): `node:sqlite` (release candidate), test runner watch mode. Frameworks keep their own ways (Nest `ConfigModule` for env).

Not widely available yet (Baseline "newly" in 2026-12): `Temporal`, `Intl.DurationFormat`. No browser use unless browserslist covers them; for heavy date math/time zones ask before adding a library. Tiny helpers (debounce, class-name join): write the few lines, no package.

## Do not
`any` · `as` to silence errors · `!` to silence null checks · `@ts-ignore` · loosening tsconfig · `enum` for new code · `Function`/`Object`/`{}` types · unvalidated `JSON.parse` result used as a typed value · floating promises · npm/yarn commands in a pnpm project.
