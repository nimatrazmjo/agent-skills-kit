# Django folder structure (apps per domain, hexagonal for complex apps)

Independent uv project.

```
apps/backoffice/ (or repo root)
  manage.py
  config/                            # project package (instead of <project>/)
    settings/ base.py  dev.py  prod.py  test.py
    urls.py  asgi.py  wsgi.py
  <project>/                         # app packages live here
    core/                            # custom User model, base models, shared permissions, pagination, exception handler
    orders/                          # SIMPLE or MEDIUM app
      models.py  admin.py  apps.py  urls.py
      services.py                    # writes (transaction.atomic)
      selectors.py                   # reads (typed QuerySets)
      api/ serializers.py  views.py  permissions.py  filters.py
      migrations/
    billing/                         # COMPLEX app: hexagonal inside the app
      domain/          entities.py  value_objects.py  errors.py  ports.py   (no django imports)
      application/     use_cases.py  queries.py
      infrastructure/  models.py (ORM)  repositories.py  gateways.py
      interface/       api/ (serializers, views, urls)  admin.py
      apps.py  migrations/
  tests/
    unit/<app>/...  integration/<app>/...  e2e/
    conftest.py  factories/
  pyproject.toml  uv.lock  Dockerfile  .python-version
```

Rules
- One app per bounded domain; custom `AUTH_USER_MODEL` in `core` from day one.
- Business writes only in `services.py` / `application/`; views and serializers stay thin.
- Apps don't import other apps' models directly for writes; call the owning app's service/selector. FK relations across apps are fine; logic is not.
- Hexagonal app: `domain/` has no Django imports; ORM models live in `infrastructure/models.py` (register via `apps.py`/`models` import so migrations work).
- Settings split by environment; secrets from env only.
- Enforce with import-linter: `independence` between apps (allow `core`), `layers` inside hexagonal apps, `forbidden` django imports in `domain`.
