---
name: nestjs
stack: nestjs
scope: project
globs: **/*.ts
description: NestJS hard rules for files in NestJS projects.
---

# NestJS rules
Details and examples: load skills `nestjs` + `typescript` + `backend-core`.

MUST
- New projects/modules (existing layout wins): skill `nestjs` `references/structure.md`, `modules/<feature>`; hexagonal (`domain/application/infrastructure/interface`) for complex modules; `domain/` has no Nest/ORM imports; tests under `test/`.
- One feature module per domain; thin controllers -> services -> repositories.
- class-validator DTOs; global `ValidationPipe({ whitelist: true, forbidNonWhitelisted: true, transform: true })`.
- Response DTOs, never ORM entities. Domain errors mapped in one exception filter to the contract error shape.
- Env validated with Zod in `ConfigModule.forRoot({ validate })`; typed `ConfigService<Env, true>`.
- Auth via guards; authorization checked per resource.
- Keep the project's test runner (Vitest needs `unplugin-swc` for decorator metadata); e2e with real test DB.

NEVER
- Business logic or ORM calls in controllers; `process.env` in services; `any` in DTOs/services.
- String injection tokens; `forwardRef` to hide bad module design; swallowing errors.
- `!` except DTO definite-assignment fields.
