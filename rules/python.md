---
name: python
stack: python
scope: file
globs: **/*.py, **/pyproject.toml
description: Python hard rules (typed, mypy --strict, ruff, uv).
---

# Python rules
Details and examples: load skill `python`.

MUST
- Modern syntax: `list[int]`, `X | None`; `type` aliases, PEP 695 generics, `typing.override` only if `requires-python` >= 3.12.
- Type every function (incl. `-> None`); code passes `mypy --strict`.
- Parse untrusted data with Pydantic models (FastAPI) or DRF serializers (Django); internal data as frozen dataclasses.
- Specific exceptions, `raise ... from e`; timezone-aware datetimes; `logging`, not `print`.
- Readable for human review: intent-revealing names, guard clauses, comments say why; no abstraction without a present need (skill `dev-workflow`).
- uv only: `uv add`, `uv sync --locked`, `uv run`. Commit `uv.lock`.
- Before done: `uv run ruff format --check . && uv run ruff check . && uv run mypy . && uv run pytest`; plus `uv run lint-imports` if contracts exist. Existing repo: only configured tools, no new errors in touched files, no unasked mass fixes or config.

NEVER
- `Any`, bare `# type: ignore` (needs `[code]` + reason), `cast()` without a runtime check.
- Old typing (`List`, `Optional`, `Union`) in new code; mutable default args; bare `except:`.
- pip/poetry commands in a uv project; black/isort/flake8 next to ruff; weakening mypy/ruff config.
