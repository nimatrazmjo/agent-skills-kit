---
name: fastapi
description: FastAPI backend patterns — APIRouter per feature, Pydantic v2 schemas, Annotated dependencies, async SQLAlchemy 2.0 sessions, exception handlers, lifespan, pydantic-settings, pytest with dependency overrides. Use when writing, changing, or reviewing FastAPI code (fastapi in pyproject.toml/requirements).
---

# FastAPI

**Builds on `python`** (3.12+, mypy --strict, ruff, uv, pytest). Load it too.

Check pyproject: `fastapi`, `pydantic` major version (v2 assumed; if v1, stop and ask), ORM (`sqlalchemy`, `sqlmodel`, `tortoise`), `alembic`, `pydantic-settings`, test tools (`pytest`, `httpx`, `pytest-asyncio`/`anyio`).

## Structure
```
app/
  main.py              # create_app(), lifespan, include_router, exception handlers
  core/config.py       # Settings(BaseSettings)
  core/db.py           # engine, async_sessionmaker, get_session dependency
  orders/
    router.py          # APIRouter(prefix="/orders", tags=["orders"])
    schemas.py         # Pydantic request/response models
    models.py          # SQLAlchemy ORM models
    service.py         # business rules
    repository.py      # queries
  tests/
alembic/
```

## Routers
```python
SessionDep = Annotated[AsyncSession, Depends(get_session)]
UserDep = Annotated[User, Depends(get_current_user)]

@router.post("", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
async def create_order(body: OrderCreate, session: SessionDep, user: UserDep) -> OrderOut:
    return await service.create_order(session, user, body)
```
- Always declare `response_model` (or return type) so output is filtered and documented.
- Dependencies via `Annotated[..., Depends(...)]` aliases.
- `async def` endpoints only call async I/O. Blocking libs -> plain `def` endpoint (runs in threadpool) or `run_in_threadpool`.

## Typing specifics
- mypy plugin `pydantic.mypy` (with `init_typed = true`, `init_forbid_extra = true`, `warn_required_dynamic_aliases = true` under `[tool.pydantic-mypy]`).
- Every endpoint has a typed return annotation that matches `response_model`; every dependency function is typed; `Annotated[...]` aliases are module-level `type`-safe names.
- Services/repositories take and return typed models or ORM classes, never `dict[str, Any]`.
- SQLAlchemy 2.0 typed ORM (`Mapped[int]`, `Mapped[str | None]`) — mypy understands it natively.

## Schemas (Pydantic v2)
- Separate `XCreate`, `XUpdate` (all optional), `XOut`. `model_config = ConfigDict(from_attributes=True, extra="forbid")` on inputs where unknown fields must be rejected.
- `@field_validator` / `@model_validator`; `model_dump()`, `model_validate()` (not v1 `dict()`/`parse_obj`).
- camelCase JSON if contract needs it: `alias_generator=to_camel, populate_by_name=True`.

## Data (SQLAlchemy 2.0)
- `Mapped[...]` / `mapped_column` models; `select()` style queries; `AsyncSession` per request via dependency with `async with` / commit in service.
- Eager-load with `selectinload` for relations in responses (async lazy loading raises).
- Alembic migration for every model change (`alembic revision --autogenerate`, then review it).

## App setup
- `lifespan` context manager for startup/shutdown (not `@app.on_event`).
- `Settings(BaseSettings)` from env, cached with `@lru_cache` getter.
- Domain exceptions + `@app.exception_handler(DomainError)` returning the contract error shape. Note: FastAPI's own validation errors are 422 — override `RequestValidationError` handler if contract says 400.

## Testing
- `app.dependency_overrides[get_session] = override` for test DB; `app.dependency_overrides[get_current_user]` for auth.
- Async: `httpx.AsyncClient(transport=ASGITransport(app=app), base_url="http://test")`. Sync: `TestClient`.
- Test DB via transaction rollback per test or a container.

## Do not
Untyped endpoints/deps · `dict` payloads instead of models · blocking calls inside `async def` · business logic in routers · returning ORM objects without response_model · Pydantic v1 APIs on v2 · `@app.on_event` · global session objects · `os.environ` scattered (use Settings).
