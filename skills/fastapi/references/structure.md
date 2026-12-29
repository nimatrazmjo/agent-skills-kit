# FastAPI folder structure (modular, hexagonal for complex modules)

Independent uv project (`pyproject.toml`, `uv.lock`, `.python-version`).

```
apps/orders-svc/ (or repo root)
  src/app/                           # src layout; package name "app" (or service name)
    main.py                          # create_app(): lifespan, routers, exception handlers
    core/                            # config.py (Settings), db.py (engine/session dep), security.py, logging.py, errors.py
    shared/                          # small cross-module helpers (pagination, ids, time)
    modules/
      customers/                     # SIMPLE module
        router.py  schemas.py  models.py  service.py  repository.py  dependencies.py
      orders/                        # COMPLEX module: hexagonal
        domain/                      # pure Python: entities, value objects, errors, ports (Protocol)
          order.py  money.py  errors.py  ports.py
        application/                 # use cases: depend on domain + ports only
          place_order.py  cancel_order.py  queries.py
        infrastructure/              # adapters: SQLAlchemy repo + ORM models, HTTP clients, mappers
          orm.py  sqlalchemy_order_repository.py  payment_client.py
        interface/                   # FastAPI: router.py, schemas.py (Pydantic I/O), dependencies.py (wire adapters)
    api.py                           # includes module routers under /api/v1
  migrations/                        # Alembic (env.py, versions/)
  tests/
    unit/modules/...                 # mirrors src/app
    integration/                     # DB/HTTP with dependency_overrides
    e2e/
    conftest.py  factories/
  pyproject.toml  uv.lock  alembic.ini  Dockerfile  .python-version
```

Rules
- Routers only in `router.py`/`interface/`; no DB access there.
- `domain/` imports no FastAPI, Pydantic, or SQLAlchemy. Ports are `typing.Protocol`.
- Module-to-module calls go through the owning module's service/application functions, never its ORM models.
- Wiring (which adapter implements which port) happens in `interface/dependencies.py` via `Depends`.
- Enforce with import-linter: one `forbidden` contract per module for its internals (`allow_indirect_imports`, so service calls stay allowed), `layers` inside hexagonal modules, and `forbidden` (`app.modules.*.domain` -> `fastapi`, `sqlalchemy`, `pydantic`).
