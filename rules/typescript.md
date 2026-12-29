---
name: typescript
stack: typescript
scope: file
globs: **/*.ts, **/*.tsx, **/*.mts, **/*.cts
description: TypeScript hard rules (strict+, no any, Zod at boundaries).
---

# TypeScript rules
Details and examples: load skill `typescript`.

MUST
- Keep tsconfig strict+ (`strict`, `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`, `noImplicitOverride`). Never loosen it to compile.
- Treat untrusted data as `unknown`; parse with Zod at boundaries (API responses, env, JSON.parse, storage, URL params); use `z.infer` types.
- Explicit return types on exported functions; `import type` for type-only imports.
- Built-ins before packages (table in skill `typescript`); keep the package the project already uses for a job, never add a second one. Frontend runtime packages: ask first.
- Model states with discriminated unions; exhaustive `switch` with `never`.
- `catch (e: unknown)` and narrow; never swallow errors (handle, or rethrow with `cause`). Await or explicitly `void` every promise.
- Readable for human review: intent-revealing names, guard clauses, comments say why; no abstraction without a present need (skill `dev-workflow`).
- Use pnpm (`pnpm install --frozen-lockfile`). Run `pnpm typecheck && pnpm lint && pnpm test` before done.

NEVER
- `any`, `as` casts to silence errors (only `as const` or right after validation), non-null `!`, `@ts-ignore`.
- New `.js`/`.jsx` source files, `enum`, `Function`/`Object`/`{}` types.
- Disable ESLint rules without `-- reason`; weaken typescript-eslint `strictTypeChecked`.
