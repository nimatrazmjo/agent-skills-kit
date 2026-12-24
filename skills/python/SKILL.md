---
name: python
description: Python language rules for every Python project (FastAPI, Django, scripts, libraries) — Python 3.12+, full type hints checked by mypy --strict, modern typing syntax, Pydantic/dataclasses at boundaries, ruff for lint and format, uv for environments and lock files, pytest. Use whenever writing, changing, or reviewing .py code or pyproject.toml. Framework skills (fastapi, django) build on this.
---

# Python (3.12+, typed)

## Project setup (uv)
- `pyproject.toml` is the single config file. `requires-python = ">=3.12"`.
- **uv** manages Python, venv, and lock: `uv sync --locked` (CI), `uv add <pkg>`, `uv add --dev <pkg>`, `uv run <cmd>`. Commit `uv.lock` and `.python-version` with an exact version (`uv python pin 3.12.16`), the same as the Docker `python:<x.y.z>` tag; Renovate updates them together.
- No `requirements.txt` as source of truth (export only if a tool needs it: `uv export`).
- Layout: `src/<package>/` for libraries; app layout per framework skill.

## Typing rules (mypy --strict)
- Every function, method, and module-level variable whose type isn't obvious has annotations, including return types (`-> None`).
- Modern syntax: `list[int]`, `dict[str, X]`, `X | None`, `type UserId = int`, generics `def first[T](xs: Sequence[T]) -> T`, `class Box[T]: ...`, `@override` (`typing.override`), `Self`.
- **No `Any`** in our code (`disallow_any_explicit` style discipline); unknown input is `object` then narrowed, or parsed into a model.
- No `# type: ignore` without an error code and reason: `# type: ignore[attr-defined]  # stub missing, see issue X`.
- `cast()` only right after a real runtime check.
- Accept abstract types (`Sequence`, `Mapping`, `Iterable`), return concrete ones.
- `Protocol` for structural interfaces; `TypedDict` for dict-shaped external data you can't model; `Literal`/`Enum` for closed sets; `Final` for constants.
- Exhaustiveness: `match` + `assert_never(x)` in the fallback.
- Use typed stubs: `django-stubs`, `djangorestframework-stubs`, `types-*` packages as dev deps.

```toml
[tool.mypy]
python_version = "3.12"
strict = true
warn_unreachable = true
enable_error_code = ["ignore-without-code", "redundant-expr", "truthy-bool"]
plugins = ["pydantic.mypy"]            # FastAPI/Pydantic projects
# Django projects: plugins = ["mypy_django_plugin.main", "mypy_drf_plugin.main"]
#                  [tool.django-stubs] django_settings_module = "project.settings"
```

## Runtime boundaries
Type hints aren't enforced at runtime. Parse untrusted data (HTTP bodies, env, files, queues) with **Pydantic v2** models (FastAPI, settings via `pydantic-settings`) or DRF serializers (Django). Internal data: `@dataclass(frozen=True, slots=True)`.

## Lint and format (ruff)
```toml
[tool.ruff]
target-version = "py312"
line-length = 100
[tool.ruff.lint]
select = ["E", "W", "F", "I", "B", "UP", "SIM", "C4", "RUF", "N", "S", "PT", "ANN", "TC", "PL", "DTZ", "ASYNC"]
ignore = ["PLR0913"]
[tool.ruff.lint.per-file-ignores]
"tests/**" = ["S101", "ANN", "PLR2004"]
```
`ruff format` (formatter) + `ruff check --fix`. No black/isort/flake8 alongside ruff.

## Code rules
- Errors: specific exception classes; never bare `except:`; `raise ... from e` when re-raising.
- No mutable default args. `pathlib` over `os.path`. f-strings. Timezone-aware datetimes (`datetime.now(UTC)`).
- Logging via `logging` (structured where configured), never `print` in app code.
- Async code: no blocking I/O in `async def`.

## Tests
- Tests in `tests/unit|integration|e2e` (mirroring the package), shared fixtures in `tests/conftest.py`.
- Import boundaries enforced with `import-linter` contracts in `pyproject.toml` (see skill `project-structure`); run `uv run lint-imports` in CI.
- `pytest` (+ `pytest-asyncio` or anyio for async), fixtures over setup classes, `pytest.mark.parametrize`. Coverage via `pytest-cov`.
- Tests are type-checked too (relaxed annotation rules only via ruff ignores).

## Commands before "done"
`uv run ruff format --check .` · `uv run ruff check .` · `uv run mypy .` · `uv run lint-imports` · `uv run pytest`

## Standard library before packages (team policy, Python 3.12+)
If the project already has a package for the job, keep it; never add a second one. Otherwise:
| Need | Stdlib | Instead of |
|---|---|---|
| Time zones, UTC | `zoneinfo.ZoneInfo`, `datetime.UTC` | pytz |
| Read TOML | `tomllib` | toml, tomli |
| Simple data classes | `dataclasses` (`slots=True`, `kw_only=True`, `frozen=True`) | attrs (unless already used); Pydantic only at I/O boundaries |
| Chunk an iterable | `itertools.batched` (3.12) | more-itertools `chunked` |
| String enums | `enum.StrEnum` | custom `str, Enum` mixins |
| Typing helpers | `typing.Self`, `typing.override` (3.12) | typing_extensions for these |
| Structured concurrency | `asyncio.TaskGroup`, `asyncio.timeout` | hand-rolled gather/cancel code |
| Secure tokens | `secrets.token_urlsafe`, `secrets.compare_digest` | random, custom compare |
| Paths, temp files | `pathlib`, `tempfile` | os.path string juggling |
| Memoize | `functools.cache` / `lru_cache` | cachetools for simple cases |
| Dependency order | `graphlib.TopologicalSorter` | toposort |
No stdlib equivalent worth using: HTTP client (use `httpx`, already the FastAPI test client), data validation (Pydantic / DRF serializers).

## Do not
Untyped functions · `Any` · bare `# type: ignore` · `typing.List/Optional/Union` old style in new code · pip/poetry commands in a uv project · committing `.venv` · naive datetimes · `print` debugging left in code.
