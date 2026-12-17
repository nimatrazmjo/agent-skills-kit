---
name: docker
description: Dockerfile and container image best practices — multi-stage builds, small pinned base images, layer caching, non-root user, .dockerignore, BuildKit secrets and cache mounts, health checks, hadolint, image tagging. Use when writing, changing, or reviewing a Dockerfile or building/publishing images.
---

# Docker (Dockerfile + images)

## Dockerfile rules
- **Multi-stage**: build stage has toolchain; final stage has only runtime + artifacts.
- **Base image**: official/verified, minimal (`-slim`, `alpine` only if musl is OK, distroless for compiled/runtime-only). Pin a version tag; pin digest (`image:tag@sha256:...`) for prod reproducibility, updated by Renovate/Dependabot.
- **Cache order**: copy dependency manifests first (`package.json` + `pnpm-lock.yaml`, `pyproject.toml` + `uv.lock`), install with frozen/locked flags, then copy source.
- **BuildKit**: `# syntax=docker/dockerfile:1`; cache mounts for package managers; secrets with `--mount=type=secret` — never `ARG`/`ENV` for secrets (they persist in image metadata).
- **Non-root**: create/use a user, `USER` before `CMD`. Files owned by root, read-only where possible.
- **One process** per container; exec-form `ENTRYPOINT`/`CMD` (`["node","dist/main.js"]`) so signals reach the process.
- `COPY` not `ADD` (unless extracting a local tar). Explicit `WORKDIR`.
- Clean package caches in the same `RUN` (`apt-get install --no-install-recommends ... && rm -rf /var/lib/apt/lists/*`).
- `.dockerignore`: `.git`, `node_modules`, `.venv`, build output, `.env*`, secrets, tests if not needed.
- `HEALTHCHECK` for plain Docker/Compose; on Kubernetes use probes instead.
- OCI labels (`org.opencontainers.image.source`, `.revision`, `.version`).

## Examples
Node + pnpm (pattern from pnpm.io/docker; pnpm image builds, plain Node image runs):
```dockerfile
# syntax=docker/dockerfile:1
FROM ghcr.io/pnpm/pnpm:<pnpm-major> AS base
RUN pnpm runtime set node <node-major> -g
WORKDIR /app
COPY pnpm-lock.yaml package.json ./
# copy pnpm-workspace.yaml / patches too if present

FROM base AS prod-deps
RUN --mount=type=cache,id=pnpm,target=/var/cache/pnpm \
    pnpm install --store-dir /var/cache/pnpm --prod --frozen-lockfile

FROM base AS build
RUN --mount=type=cache,id=pnpm,target=/var/cache/pnpm \
    pnpm install --store-dir /var/cache/pnpm --frozen-lockfile
COPY . .
RUN pnpm run build

FROM node:<node-major>-slim
ENV NODE_ENV=production
WORKDIR /app
COPY --from=prod-deps --chown=node:node /app/node_modules ./node_modules
COPY --from=build --chown=node:node /app/dist ./dist
COPY --chown=node:node package.json ./
USER node
EXPOSE 3000
CMD ["node", "dist/main.js"]
```
- Monorepo: `pnpm deploy --filter=<app> --prod /prod/<app>` in the build stage, copy `/prod/<app>` to the runtime stage.
- No BuildKit cache in CI: use `pnpm fetch` (lockfile-only layer) then `pnpm install --offline --frozen-lockfile`.

Python + uv (pattern from astral-sh/uv-docker-example):
```dockerfile
# syntax=docker/dockerfile:1
FROM ghcr.io/astral-sh/uv:python3.12-<debian>-slim AS build
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_NO_DEV=1 UV_PYTHON_DOWNLOADS=0
WORKDIR /app
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-install-project
COPY . /app
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked

# final base must match the builder's Python path (same version + Debian release)
FROM python:3.12-slim-<debian>
RUN groupadd --system --gid 999 nonroot && useradd --system --gid 999 --uid 999 --create-home nonroot
COPY --from=build --chown=nonroot:nonroot /app /app
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
USER nonroot
WORKDIR /app
CMD ["fastapi", "run", "--host", "0.0.0.0", "app/main.py"]
```
Django: same build; `CMD ["gunicorn", "project.wsgi", ...]` (or uvicorn/ASGI); run `collectstatic` in the build stage.
Static FE (Angular/React): build stage with Node, final stage nginx-unprivileged (or similar) serving the build output with SPA fallback.
(Fill `<...>` from the project: `packageManager` / `.nvmrc` / `.python-version`. Never invent versions.)

## Images
- Tags: immutable `git-sha` (+ semver on release). Never deploy `latest`. Deploy by digest when possible.
- Multi-arch with `docker buildx build --platform linux/amd64,linux/arm64` if needed.
- Scan + SBOM + sign: see `devsecops`.

## Validate
`hadolint Dockerfile` · `docker build` · `docker run --rm` smoke test · `trivy image <img>`.

## Do not
`latest` base or deploy tag · run as root · secrets in `ARG`/`ENV`/layers · `ADD` remote URLs · `apt-get upgrade` in image · copy whole context before installing deps · shell-form CMD for the main process.
