---
name: backend-core
description: Framework-neutral backend rules (layering, validation, errors, auth, data access, config, logging, testing). Use together with the nestjs, fastapi, or django skill for any backend work (endpoints, services, auth, permissions, database access, API security).
---

# Backend Core

Folder layout: framework skill `references/structure.md`; repo layout: skill `project-structure`.

Framework-specific patterns are in `nestjs` / `fastapi` / `django`; language rules in `typescript` (NestJS) or `python` (FastAPI, Django) — always load the language skill too. This file only holds rules true for all.

## Layering
`transport (controller/router/view) -> service (business rules) -> repository/ORM (data)`
- Transport: parse + validate input, call service, map result/errors to HTTP. No business logic.
- Service: business rules, transactions. No HTTP objects (request/response) inside.
- Data: queries only.

## Validation and errors
- Validate every input at the boundary with the framework's schema tool. Reject unknown fields.
- Domain errors are typed (e.g. `NotFound`, `Conflict`) and mapped to HTTP in ONE place (filter / exception handler / middleware) using the error shape from `api-contract`.
- Never leak stack traces or SQL errors to clients.

## Auth
- Authenticate in middleware/guard/dependency. Authorize per resource (ownership/role) in service or a dedicated policy, on every endpoint.

## Security and resilience
- CORS: explicit origin list; never `*` with credentials. CSRF protection when auth uses cookies.
- Rate limit auth, password reset and expensive endpoints. Cap body, upload and page size.
- Passwords: argon2id or bcrypt. Tokens: verify signature, expiry, issuer, audience; short-lived; revocable refresh.
- Uploads: check size and type server-side; never use the client filename as a path.
- Outbound calls: timeout on every one; retry only idempotent calls, with backoff. User-supplied URLs: allowlist, block private ranges (SSRF).
- Retriable writes with side effects (payments, emails): idempotency key.
- Graceful shutdown: stop accepting, finish in-flight, close pools.

## Data
- Migrations for every schema change; never edit an applied migration.
- Watch N+1: eager-load relations used in the response.
- Multi-write operations in a transaction.
- Pagination on every list endpoint.

## Config and ops
- Config from env, validated at startup; fail fast if missing.
- Structured logs (JSON) with request id; no secrets / PII in logs.
- Health endpoint.

## Testing
- Unit: services with fake repositories.
- Integration/e2e: real HTTP against the app with a real test DB (container or sqlite only if the ORM behaves the same).
- One test per error path in the contract (400 or 422 per framework, 401/403/404/409).
