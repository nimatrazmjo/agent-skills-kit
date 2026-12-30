---
name: django
description: Django and Django REST Framework patterns — apps per domain, models and migrations, service layer, DRF serializers/viewsets/permissions, query optimization, settings, pytest-django. Use when writing, changing, or reviewing Django code (manage.py, django in requirements/pyproject, models.py, serializers.py).
---

# Django + DRF

Folder layout (apps per domain; hexagonal for complex apps; tests in `tests/`): read `references/structure.md`. Repo-level layout: skill `project-structure`.

**Builds on `python`** (mypy --strict, ruff, uv, pytest). Load it too. Also load `backend-core`. If a skill named here is not installed, say so.

Check: `django` version, `djangorestframework`, `drf-spectacular`, `django-filter`, `pytest-django`, settings layout. Follow what exists.

## Structure
Full tree and dependency rules: `references/structure.md`.
One app per bounded domain. Custom `User` model from day one (`AUTH_USER_MODEL`).

## Typing specifics
- Dev deps `django-stubs[compatible-mypy]` + `djangorestframework-stubs`; mypy plugins `mypy_django_plugin.main`, `mypy_drf_plugin.main`; `[tool.django-stubs] django_settings_module = "config.settings.dev"`.
- Typed services/selectors: `def list_orders(*, user: User) -> QuerySet[Order]:`; keyword-only args.
- Request user typing: use a typed `AuthenticatedRequest`/helper instead of casting `request.user` everywhere.
- Serializers: typed `validate_*` methods; return types on custom fields/methods.
- `ModelAdmin[Order]`, `models.Manager["Order"]` generics where the stubs support them.

## Models
- Explicit `on_delete`, `related_name`, `Meta.indexes`/`constraints` (`UniqueConstraint`, `CheckConstraint`).
- Small invariant methods on the model are fine; multi-model workflows go in `services.py`.
- Every model change => `makemigrations`, review the file, commit it. Data migrations via `RunPython` with reverse function.
- Before done: `manage.py check` and `manage.py makemigrations --check --dry-run`. Populated tables: load skill `database` and review `manage.py sqlmigrate <app> <migration>`.

## Services
```python
@dataclass(frozen=True, slots=True)
class OrderInput:
    sku: str


@transaction.atomic
def create_order(*, user: User, data: OrderInput) -> Order:  # view builds it from validated_data
    stock = Stock.objects.select_for_update().get(sku=data.sku)  # lock before read-modify-write
    if stock.quantity < 1:
        raise OutOfStockError(data.sku)
    stock.quantity -= 1
    stock.save(update_fields=["quantity"])
    order = Order.objects.create(owner=user, sku=data.sku)
    transaction.on_commit(partial(send_confirmation, order.pk))  # never before commit
    return order
```
- Keyword-only args; called from views, tasks, management commands alike.
- Tasks, emails, webhooks, external calls: `transaction.on_commit`; test with `django_capture_on_commit_callbacks`.
- Read-modify-write: `select_for_update()`, an `F()` conditional update, or a DB constraint. Add a concurrency test on Postgres (`django_db(transaction=True)`; SQLite ignores row locks).

## DRF
- Serializers validate input (`validate_<field>`, `validate`). Separate input vs output serializers when shapes differ.
- Views thin: validate with serializer, call service, return output serializer.
- `ModelViewSet` only when CRUD is truly standard; otherwise `GenericAPIView` / `APIView`.
- Permissions on every view: `permission_classes`. Filter querysets by user (`get_queryset`) for ownership.
- `has_object_permission` runs only via `get_object()` / `check_object_permissions()`, never for list or create: call it explicitly in `APIView`/function views, filter lists, set owner server-side. Test another user's object.
- Writable related fields: scope their `queryset` to the request user. Explicit `fields` on every serializer, never `"__all__"`; return serializer output, never model instances.
- Unknown fields are silently ignored by serializers: reject them in `validate` (compare `self.initial_data` keys) per `backend-core`.
- DRF >=3.18: `many=True` errors are a dict, not a list; handle in the exception handler.
- Pagination and error handler (`EXCEPTION_HANDLER`) set globally in `REST_FRAMEWORK` settings to match `api-contract`.
- OpenAPI via `drf-spectacular`; commit exported schema.

## Queries
- `select_related` (FK/one-to-one) and `prefetch_related` (M2M/reverse) for every relation used by serializers. Check with `django-debug-toolbar` or `assertNumQueries`.
- `.only()/.values()` for heavy reads; `F()` / `update()` for atomic counters; `bulk_create` for batches.

## Security
- `manage.py check --deploy` with prod settings in CI; `DEBUG=False`, `ALLOWED_HOSTS` explicit, secure cookies, HSTS.
- Keep CSRF on for cookie auth. CORS: explicit origins. DRF `DEFAULT_PERMISSION_CLASSES = IsAuthenticated`; throttle auth and expensive views.
- Django >=6.0: CSP via `SECURE_CSP` + CSP middleware.

## Newer features (use only if the installed version has them)
- 6.0: `django.tasks` (defines and enqueues; production needs a third-party backend/worker), `SECURE_CSP`.
- 6.1: `QuerySet.fetch_mode(models.FETCH_PEERS | models.FETCH_RAISE)`, `models.DB_CASCADE` (database-level, skips signals), `MAILERS` replaces `EMAIL_*` (deprecated).

## Testing
- pytest-django: `@pytest.mark.django_db`, factories (factory_boy if present), `APIClient` with `force_authenticate`.
- Test permissions (other user's object => 403/404) and query counts on list endpoints.

## Do not
Business logic in views/serializers' `save` sprawl · queries in loops (N+1) · raw SQL with string formatting · editing applied migrations · `settings` secrets hard-coded · missing permission classes · untyped services/selectors · `# type: ignore` to bypass stubs · `null=True` on string fields (use `blank=True, default=""`).
