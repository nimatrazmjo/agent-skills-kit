---
name: nestjs
description: NestJS backend patterns — feature modules, thin controllers, services, DTO validation with class-validator, guards, exception filters, config, Swagger/OpenAPI, unit and e2e tests. Use when writing, changing, or reviewing NestJS code (@nestjs/core in package.json, *.module.ts, *.controller.ts).
---

# NestJS

Folder layout (modular; hexagonal for complex modules; tests in `test/`): read `references/structure.md`. Repo-level layout: skill `project-structure`.

**Builds on `typescript`** (strict+, no `any`/casts, typescript-eslint, Prettier, pnpm). Load it too. Also load `backend-core`. If a skill named here is not installed, say so.

Check package.json: `@nestjs/core` version, ORM (`@prisma/client`, `typeorm`, `@mikro-orm/*`, `mongoose`), `@nestjs/swagger`, `@nestjs/config`. Follow what exists.

## Version (v11 and v12 both supported)
Never upgrade a major unasked. On v12:
- Core packages are ESM-only; CommonJS apps keep working via `require(esm)` (Node >=20.19 or >=22.12). CLI generators need a newer Node (22.22.3+, 24.15+, 26+). Staying on Jest needs Node >=24.9.
- Standard Schema is built in: `@Body({ schema })` + `StandardSchemaValidationPipe`; `ConfigModule.forRoot({ validationSchema })` takes a Zod schema directly. Use only where the project already chose schema-first; otherwise keep class-validator.

## TypeScript specifics for Nest
- tsconfig keeps strict+ and adds what Nest needs: `experimentalDecorators: true`, `emitDecoratorMetadata: true` (required by Nest's docs; not an experimental API in the sense of the stable-only rule). (`verbatimModuleSyntax` can conflict with decorator metadata/CommonJS setups — if the project is CommonJS, keep `isolatedModules` and drop `verbatimModuleSyntax` with a comment.)
- DTO properties use definite assignment (`name!: string`) — the only allowed `!`; class-validator enforces it at runtime.
- Request validation: **class-validator DTOs** (Nest default). Zod is used for env/config validation and for parsing external API payloads.
- Typed config: `ConfigModule.forRoot({ validate: (cfg) => Env.parse(cfg) })` with a Zod `Env` schema; inject `ConfigService<Env, true>` and read with `get('PORT', { infer: true })`.
- Typed injection tokens: `InjectionToken`/`Symbol` + interface, not string tokens.

## Structure
Full tree and dependency rules: `references/structure.md`.
One feature = one module. Export only what other modules need.

## Bootstrap (main.ts)
```ts
app.useGlobalPipes(new ValidationPipe({ whitelist: true, forbidNonWhitelisted: true, transform: true }));
app.useGlobalFilters(new ProblemDetailsFilter());   // maps domain errors -> api-contract error shape
app.enableShutdownHooks();
```

## Controllers
- Thin: decorators, DTO in, call service, return DTO. No ORM calls, no business rules.
- Correct codes: `@HttpCode(204)` for no body; `@Post` returns 201 by default.
- Parse params with pipes: `@Param('id', ParseUUIDPipe) id: string`.
- Swagger: `@ApiTags`, `@ApiOkResponse({ type })` etc., or the swagger CLI plugin, so the spec stays generated.

## DTOs
- Classes with `class-validator` + `class-transformer` decorators. Separate Create/Update DTOs (`PartialType(CreateDto)` from `@nestjs/swagger` or `@nestjs/mapped-types`).
- Response DTOs: never return ORM entities directly (leaks fields, lazy relations).

## Services
- Injected via constructor (Nest idiom). Throw domain errors or Nest `NotFoundException`/`ConflictException`; pick one convention per project.
- Transactions: ORM transaction API (`prisma.$transaction`, `DataSource.transaction`) inside the service.

## Cross-cutting
- Auth: guard (`@UseGuards(JwtAuthGuard)` or global guard + `@Public()` decorator). Roles/ownership: guard or policy in service.
- Config: `ConfigModule.forRoot({ isGlobal: true, validate })` with schema validation; inject `ConfigService`, never `process.env` in features.
- Logging: built-in `Logger` or pino (`nestjs-pino`) if present.
- Avoid circular module deps; if `forwardRef` seems needed, extract a shared module instead.

## Security
- `helmet` (or Fastify equivalent), `enableCors` with an explicit origin list (never `*` with credentials), `@nestjs/throttler` on auth and expensive routes, body size limit. Ask before adding a package.
- JWT: verify signature, `exp`, `iss`, `aud`, fixed algorithm list. Passwords: argon2id or bcrypt, never a plain hash. Full list: skill `backend-core`.

## Testing
- Existing project: keep its runner (Jest or Vitest). New project: CLI default for ESM is Vitest; CommonJS defaults to Jest, Vitest preferred.
- Vitest with decorators needs `unplugin-swc` (esbuild alone does not emit decorator metadata, which Nest DI needs): `.swcrc` with `legacyDecorator` + `decoratorMetadata`, `swc.vite({ module: { type: 'es6' } })` in `vitest.config.ts`, separate `vitest.config.e2e.ts`. New ESM Nest projects may already ship this setup — check first.
- Unit: `Test.createTestingModule({ providers: [OrdersService, { provide: OrdersRepository, useValue: fakeRepo }] })`.
- E2E: `test/e2e/*.e2e-spec.ts`, boot `AppModule` with real test DB, `supertest` against `app.getHttpServer()`. Apply the same global pipes/filters as main.ts.

## Do not
Business logic in controllers · return entities · `process.env` in services · disable ValidationPipe whitelist · `any` DTOs or `any` in services · `@Inject('string')` tokens · catch-and-swallow errors · `forwardRef` as a fix for bad module design.
