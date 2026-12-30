---
name: django
stack: django
scope: project
globs: **/*.py, **/templates/**/*.html
description: Django/DRF hard rules for files in Django projects.
---

# Django rules
Details and examples: load skills `django` + `python` + `backend-core`.

MUST
- New projects/apps (existing layout wins): skill `django` `references/structure.md`, apps per domain with `services.py`/`selectors.py`; hexagonal for complex apps; import-linter contracts; tests under `tests/`.
- Apps per domain; writes in `services.py` (`@transaction.atomic`, keyword-only args), complex reads in `selectors.py`.
- Typed with `django-stubs` + `djangorestframework-stubs`; `QuerySet[Model]` return types.
- DRF: serializers validate input; thin views; `permission_classes` on every view + object-level checks; `get_queryset` filtered by user.
- `select_related`/`prefetch_related` for every relation a serializer uses; `assertNumQueries` on list endpoints.
- Migration for every model change, reviewed and committed; constraints/indexes in `Meta`.

NEVER
- Queries in loops (N+1); raw SQL with string formatting; editing applied migrations.
- Missing permission classes; hard-coded secrets in settings; `null=True` on string fields.
- Untyped services/selectors; `# type: ignore` to bypass stubs.
