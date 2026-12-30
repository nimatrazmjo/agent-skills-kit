---
name: api-contract
description: Design or change the contract between frontend and backend (REST endpoints, request/response shapes, error format, OpenAPI spec, shared types). Use before implementing an endpoint and its client, when adding or changing an API, or when FE and BE disagree on a shape.
---

# API Contract

## Existing API first
Read its spec and handlers before designing. Match its error shape, pagination, casing and status codes; never convert them unasked. Defaults below are for new APIs only.

Implementing the endpoint too? Load the framework skill (`nestjs`, `fastapi`, `django`, `react`, `angular`) before writing code.

## Source of truth
- Follow the project's existing flow, code-first or contract-first. New API: contract-first.
- **Monorepo**: `contracts/openapi/<service>.yaml`. **Separate repos**: spec lives in the BE repo, FE pins a version/commit; contract change = BE PR first.
- Contract-first: hand-write the spec; FE generates a typed client from it.
- Code-first (`@nestjs/swagger`, FastAPI `/openapi.json`, `drf-spectacular`): never hand-edit the generated file. When FE needs the contract before BE is built, agree a draft in the plan, or export from DTO/schema stubs; the generated spec then replaces the draft, diffed against it. Commit the export.

## Design rules
- Resource nouns, plural: `GET /orders`, `GET /orders/{id}`, `POST /orders`, `PATCH /orders/{id}`.
- JSON field case: pick one per API (camelCase recommended for JS FEs) and enforce it in BE serialization.
- Status codes: 200 read/update, 201 create (+ `Location`), 204 no body, 401 no auth, 403 forbidden, 404 missing, 409 conflict, 413 too large, 429 rate limited (+ `Retry-After`). Validation: framework default (400 NestJS/DRF, 422 FastAPI); state which in the spec. That default covers the status only: remap the body to the error shape (Nest `exceptionFactory`, FastAPI `RequestValidationError` handler, DRF `EXCEPTION_HANDLER`).
- One error shape everywhere. Default: RFC 9457 problem details, `Content-Type: application/problem+json`:
  `{ "type", "title", "status", "detail", "errors": [{ "field", "message" }] }`
- Pagination default: cursor, `?limit=&cursor=` -> `{ items, nextCursor }` (`nextCursor: null` at the end). Offset (`page`/`size`) only if the UI needs page numbers. Same style across all list endpoints. DRF's default envelope differs: override it.
- Auth: declare `securitySchemes` and per-operation exceptions. Existing scheme wins; new APIs: HttpOnly cookie + CSRF for browser clients (see `frontend-core`), bearer JWT for service and mobile clients.
- Retriable side-effect `POST`s accept `Idempotency-Key`. Filtering/sorting: named query params, `sort=-createdAt`, allowlisted fields.
- Dates: ISO 8601 UTC strings. Money: integer minor units or decimal string, never float.
- IDs: opaque strings to the client.

```yaml
/orders:
  get:
    parameters:
      - { name: limit, in: query, schema: { type: integer, minimum: 1, maximum: 100, default: 20 } }
      - { name: cursor, in: query, schema: { type: string } }
    responses:
      "200": { description: OK, content: { application/json: { schema: { $ref: "#/components/schemas/OrderPage" } } } }
      "401": { $ref: "#/components/responses/Problem" }
```

## Change rules
- Safe: new endpoint, new optional request field, new response field.
- **Breaking**, request: new required input, field made required, tighter validation.
- **Breaking**, response: field made optional/nullable, new enum value.
- **Breaking**, either: field removed/renamed, type changed, endpoint removed, default, status code or auth changed.
- Breaking => version it (`/v2`) or deprecate first, and tell the user.
- Before done: export/lint the spec, check drift and breaking changes: `references/verification.md`.

## Output of this skill
1. Spec diff (paths, schemas, errors).
2. List of BE and FE tasks it implies.
3. Example request/response per endpoint.
