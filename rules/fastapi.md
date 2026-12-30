---
name: fastapi
stack: fastapi
scope: project
globs: **/*.py
description: FastAPI hard rules for files in FastAPI projects.
---

# FastAPI rules
Details and examples: load skills `fastapi` + `python` + `backend-core`.

MUST
- New projects/modules (existing layout wins): skill `fastapi` `references/structure.md`, `src/app/modules/<feature>`; hexagonal for complex modules; import-linter contracts; tests under `tests/`.
- `APIRouter` per feature; routers -> services -> repositories.
- Pydantic v2 models for input/output (`XCreate`, `XUpdate`, `XOut`); `response_model` or typed return on every endpoint.
- Dependencies via `Annotated[..., Depends(...)]`; typed dependency functions.
- Async SQLAlchemy 2.x (`Mapped[...]`, `select()`), `selectinload` for relations in responses; Alembic migration per model change.
- `lifespan` for startup/shutdown; `pydantic-settings` for config; one exception handler mapping domain errors.
- Tests with `dependency_overrides` and `httpx.AsyncClient(transport=ASGITransport(app=app))`.

NEVER
- Blocking I/O inside `async def`; business logic in routers; returning ORM objects without a response model.
- `dict` payloads instead of models; Pydantic v1 APIs; `@app.on_event`; global DB sessions; `os.environ` scattered.
