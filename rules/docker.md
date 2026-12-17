---
name: docker
stack: docker
scope: file
globs: **/Dockerfile, **/Dockerfile.*, **/*.Dockerfile, **/Containerfile, **/.dockerignore
description: Dockerfile hard rules.
---

# Docker rules
Details and examples (pnpm, uv): load skills `docker` + `devops-core`.

MUST
- `# syntax=docker/dockerfile:1`; multi-stage; minimal official base pinned by version (digest for prod).
- Copy lock files first and install with frozen/locked flags (`pnpm install --frozen-lockfile`, `uv sync --locked`), then copy source.
- BuildKit cache mounts; secrets via `--mount=type=secret`.
- Non-root `USER`; exec-form `CMD`/`ENTRYPOINT`; `.dockerignore` excludes `.git`, `node_modules`, `.venv`, `.env*`.
- Validate: `hadolint`, build, smoke run, `trivy image` (fail on CRITICAL/HIGH).

NEVER
- `latest` tags; running as root; secrets in `ARG`/`ENV`/layers; `ADD` remote URLs.
- `apt-get upgrade` in images; copying the whole context before dependency install.
- `docker push` without user approval.
