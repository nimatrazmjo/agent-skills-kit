---
name: testing-python
stack: python
scope: file
globs: **/test_*.py, **/*_test.py, **/tests/**/*.py, **/conftest.py
description: Testing hard rules for Python test files.
---

# Python testing rules
Details: skills `python` + the framework skill (`fastapi`, `django`) + `backend-core`.

MUST
- Tests live in `tests/unit` (mirrors the package), `tests/integration`, `tests/e2e`; fixtures in `tests/conftest.py`, factories in `tests/factories`.
- pytest style: plain functions, fixtures in `conftest.py`, `pytest.mark.parametrize` for cases.
- Test behaviour through public APIs: FastAPI via `httpx.AsyncClient` + `dependency_overrides`; Django via `APIClient` + `@pytest.mark.django_db`.
- Real test database (transaction rollback per test or container); factories for data.
- Cover every error status in the API contract and permission cases (other user's object).
- Deterministic: freeze time, seed randomness, no order dependence. Test code is type-annotated.

NEVER
- New `unittest.TestCase` classes (unless the project already uses them); committed `skip` without reason.
- Real external network calls; `time.sleep` to wait; mocking the code under test.
- Asserting on log text or private attributes instead of results.
