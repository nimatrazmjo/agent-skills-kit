---
name: django
description: Django and Django REST Framework patterns — apps per domain, models and migrations, service layer, DRF serializers/viewsets/permissions, query optimization, settings, pytest-django. Use when writing, changing, or reviewing Django code (manage.py, django in requirements/pyproject, models.py, serializers.py).
---

# Django + DRF

**Builds on `python`** (3.12+, mypy --strict, ruff, uv, pytest). Load it too.

Check: `django` version, `djangorestframework`, `drf-spectacular`, `django-filter`, `pytest-django`, settings layout. Follow what exists.

## Structure
```
project/settings/{base,dev,prod}.py     # env via django-environ or os.environ in ONE place
apps/orders/
  models.py
  services.py      # write operations / business rules
  selectors.py     # read queries (optional, for complex reads)
  serializers.py
  views.py         # DRF views/viewsets
  urls.py
  permissions.py
  admin.py
  migrations/
  tests/
```
One app per bounded domain. Custom `User` model from day one (`AUTH_USER_MODEL`).

## Typing specifics
- Dev deps `django-stubs[compatible-mypy]` + `djangorestframework-stubs`; mypy plugins `mypy_django_plugin.main`, `mypy_drf_plugin.main`; `[tool.django-stubs] django_settings_module = "project.settings"`.
- Typed services/selectors: `def list_orders(*, user: User) -> QuerySet[Order]:`; keyword-only args.
- Request user typing: use a typed `AuthenticatedRequest`/helper instead of casting `request.user` everywhere.
- Serializers: typed `validate_*` methods; return types on custom fields/methods.
- `ModelAdmin[Order]`, `models.Manager["Order"]` generics where the stubs support them.

## Models
- Explicit `on_delete`, `related_name`, `Meta.indexes`/`constraints` (`UniqueConstraint`, `CheckConstraint`).
- Small invariant methods on the model are fine; multi-model workflows go in `services.py`.
- Every model change => `makemigrations`, review the file, commit it. Data migrations via `RunPython` with reverse function.

## Services
```python
@transaction.atomic
def create_order(*, user: User, data: dict) -> Order:
    order = Order.objects.create(owner=user, **data)
    ...
    return order
```
Keyword-only args; called from views, tasks, management commands alike.

## DRF
- Serializers validate input (`validate_<field>`, `validate`). Separate input vs output serializers when shapes differ.
- Views thin: validate with serializer, call service, return output serializer.
- `ModelViewSet` only when CRUD is truly standard; otherwise `GenericAPIView` / `APIView`.
- Permissions on every view: `permission_classes` + object-level `has_object_permission`. Filter querysets by user (`get_queryset`) for ownership.
- Pagination and error handler (`EXCEPTION_HANDLER`) set globally in `REST_FRAMEWORK` settings to match `api-contract`.
- OpenAPI via `drf-spectacular`; commit exported schema.

## Queries
- `select_related` (FK/one-to-one) and `prefetch_related` (M2M/reverse) for every relation used by serializers. Check with `django-debug-toolbar` or `assertNumQueries`.
- `.only()/.values()` for heavy reads; `F()` / `update()` for atomic counters; `bulk_create` for batches.

## Testing
- pytest-django: `@pytest.mark.django_db`, factories (factory_boy if present), `APIClient` with `force_authenticate`.
- Test permissions (other user's object => 403/404) and query counts on list endpoints.

## Do not
Business logic in views/serializers' `save` sprawl · queries in loops (N+1) · raw SQL with string formatting · editing applied migrations · `settings` secrets hard-coded · missing permission classes · untyped services/selectors · `# type: ignore` to bypass stubs · `null=True` on string fields (use `blank=True, default=""`).
