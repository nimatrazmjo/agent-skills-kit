---
name: api-contract
description: Design or change the contract between frontend and backend (REST endpoints, request/response shapes, error format, OpenAPI spec, shared types). Use before implementing an endpoint and its client, when adding or changing an API, or when FE and BE disagree on a shape.
---

# API Contract

## Source of truth
- **Monorepo**: `contracts/openapi.yaml` (or the BE framework's generated spec committed to the repo). FE generates a typed client from it.
- **Separate repos**: spec lives in the BE repo; FE pins a version/commit of it. Contract change = BE PR first, FE follows.
- NestJS: `@nestjs/swagger` decorators generate the spec. FastAPI: `/openapi.json` is generated from Pydantic models. Django REST: use `drf-spectacular`. Commit the exported spec so FE can diff it.

## Design rules
- Resource nouns, plural: `GET /orders`, `GET /orders/{id}`, `POST /orders`, `PATCH /orders/{id}`.
- JSON field case: pick one per API (camelCase recommended for JS FEs) and enforce it in BE serialization.
- Status codes: 200 read/update, 201 create (+ `Location`), 204 no body, 400 validation, 401 no auth, 403 forbidden, 404 missing, 409 conflict, 422 only if the framework uses it (FastAPI does) — document which.
- One error shape everywhere, e.g. RFC 9457 problem details:
  `{ "type", "title", "status", "detail", "errors": [{ "field", "message" }] }`
- Pagination: `?limit=&cursor=` (or `page=&size=`) and a response envelope `{ items, nextCursor }`. Same style across all list endpoints.
- Dates: ISO 8601 UTC strings. Money: integer minor units or decimal string, never float.
- IDs: opaque strings to the client.

## Change rules
- Additive change (new optional field, new endpoint) = safe.
- Removing/renaming a field, changing a type, making a field required = **breaking**: version it (`/v2`) or deprecate first. Call it out to the user.

## Output of this skill
1. Spec diff (paths, schemas, errors).
2. List of BE and FE tasks it implies.
3. Example request/response per endpoint.
