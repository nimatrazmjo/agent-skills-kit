---
name: docker
stack: docker
scope: file
globs: **/Dockerfile, **/Dockerfile.*, **/*.Dockerfile, **/Containerfile, **/.dockerignore
description: Dockerfile hard rules.
---

# Docker rules
Details and examples (pnpm, uv): load skills `docker` + `devops-core`; pinning: `renovate`.

MUST
- `# syntax=docker/dockerfile:<x.y.z>`; multi-stage; minimal official base at an exact version tag (`node:24.24.0-slim`), same as `.nvmrc` / `.python-version`; tools via pinned `COPY --from=<image>:<x.y.z>`.
- Copy lock files first and install with frozen/locked flags (`pnpm install --frozen-lockfile`, `uv sync --locked`), then copy source.
- BuildKit cache mounts; secrets via `--mount=type=secret`.
- Non-root numeric `USER` (`USER 1000`), app files root-owned; exec-form `CMD`/`ENTRYPOINT`; `.dockerignore` excludes `.git`, `node_modules`, `.venv`, `.env*`.
- Validate: `hadolint`, build, smoke run, `trivy image --severity CRITICAL,HIGH --exit-code 1`.

NEVER
- `latest` or major-only tags (`node:24`); tool versions in `RUN` lines; running as root; secrets in `ARG`/`ENV`/layers; `ADD` remote URLs.
- `apt-get upgrade` in images; copying the whole context before dependency install.
- `docker push` without user approval.
