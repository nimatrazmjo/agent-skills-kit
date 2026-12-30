# Contract verification

Use the project's existing tools; a missing one is a new dependency (ask).

1. Export (code-first):
   - FastAPI: script that dumps `app.openapi()` to the contract path.
   - Django REST: `python manage.py spectacular --file <path>`.
   - NestJS: script that builds the app, calls `SwaggerModule.createDocument(app, config)` and writes the result.
2. Drift (CI): export, then `git diff --exit-code <path>`.
3. Lint: `redocly lint <spec>` or Spectral.
4. Breaking: `oasdiff breaking <base-spec> <new-spec> --fail-on ERR`; read the `WARN` lines too.
5. Client: regenerate (e.g. `openapi-typescript`), then `tsc --noEmit`.
6. Errors: documented responses match what the server sends, including FastAPI's default 422 body (replace it in the spec when remapped).
