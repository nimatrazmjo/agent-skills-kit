---
name: api-contract
description: Design or change the contract between frontend and backend (REST endpoints, request/response shapes, error format, OpenAPI spec, shared types). Use before implementing an endpoint and its client, when adding or changing an API, or when FE and BE disagree on a shape.
---

# API Contract

## Source of truth
- **Monorepo**: `contracts/openapi/<service>.yaml`. BE generates the spec (code-first) -> export it there, never hand-edit; otherwise hand-write it (contract-first). FE generates a typed client from it.
- **Separate repos**: spec lives in the BE repo; FE pins a version/commit of it. Contract change = BE PR first, FE follows.
- NestJS: `@nestjs/swagger` decorators generate the spec. FastAPI: `/openapi.json` is generated from Pydantic models. Django REST: use `drf-spectacular`. Commit the exported spec so FE can diff it.

## Design rules
- Resource nouns, plural: `GET /orders`, `GET /orders/{id}`, `POST /orders`, `PATCH /orders/{id}`.
- JSON field case: pick one per API (camelCase recommended for JS FEs) and enforce it in BE serialization.
- Status codes: 200 read/update, 201 create (+ `Location`), 204 no body, 401 no auth, 403 forbidden, 404 missing, 409 conflict, 413 too large, 429 rate limited (+ `Retry-After`). Validation: framework default (400 NestJS/DRF, 422 FastAPI); state which in the spec.
- One error shape everywhere. Default: RFC 9457 problem details, `Content-Type: application/problem+json`:
  `{ "type", "title", "status", "detail", "errors": [{ "field", "message" }] }`
- Pagination default: cursor, `?limit=&cursor=` -> `{ items, nextCursor }` (`nextCursor: null` at the end). Offset (`page`/`size`) only if the UI needs page numbers. Same style across all list endpoints. DRF's default envelope differs: override it.
- Auth: declare `securitySchemes` (default bearer JWT) and per-operation exceptions.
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
- Additive change (new optional field, new endpoint) = safe.
- Removing/renaming a field, changing a type, making a field required = **breaking**: version it (`/v2`) or deprecate first. Call it out to the user.

## Output of this skill
1. Spec diff (paths, schemas, errors).
2. List of BE and FE tasks it implies.
3. Example request/response per endpoint.
