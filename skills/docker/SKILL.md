---
name: docker
description: Dockerfile and container image best practices — multi-stage builds, small base images pinned to exact version tags, layer caching, non-root user, .dockerignore, BuildKit secrets and cache mounts, health checks, hadolint, semver image tags with registry tag immutability. Use when writing, changing, or reviewing a Dockerfile or building/publishing images.
---

# Docker (Dockerfile + images)

Pinning policy and Renovate config: skill `renovate`.

## Dockerfile rules
- **Multi-stage**: build stage has toolchain; final stage has only runtime + artifacts.
- **Base image**: official/verified, minimal (`-slim`, `alpine` only if musl is OK, distroless for compiled/runtime-only). **Exact version tag** (`node:24.24.0-slim`, `python:3.12.16-slim-trixie`); never `latest` or major-only (`node:24`). Same for `COPY --from=<image>` and `# syntax=`. Renovate updates them.
- Same runtime version everywhere: Node tag = `.nvmrc`, Python tag = `.python-version`, pnpm image = `packageManager`.
- No tool versions inside `RUN` lines (`npm i -g x@1.2.3`, `curl .../v1.2.3/...`): Renovate can't update them. Copy the tool from a pinned image with `COPY --from` instead.
- **Cache order**: copy dependency manifests first (`package.json` + `pnpm-lock.yaml`, `pyproject.toml` + `uv.lock`), install with frozen/locked flags, then copy source.
- **BuildKit**: `# syntax=docker/dockerfile:<x.y.z>`; cache mounts for package managers; secrets with `--mount=type=secret` — never `ARG`/`ENV` for secrets (they persist in image metadata).
- **Non-root**: create/use a user; `USER` with a numeric UID (`USER 1000`) before `CMD`, so Kubernetes `runAsNonRoot` can verify it. Files owned by root, read-only where possible.
- **One process** per container; exec-form `ENTRYPOINT`/`CMD` (`["node","dist/main.js"]`) so signals reach the process.
- `COPY` not `ADD` (unless extracting a local tar). Explicit `WORKDIR`.
- Clean package caches in the same `RUN` (`apt-get install --no-install-recommends ... && rm -rf /var/lib/apt/lists/*`).
- `.dockerignore`: `.git`, `node_modules`, `.venv`, build output, `.env*`, secrets, tests if not needed.
- `HEALTHCHECK` for plain Docker/Compose; on Kubernetes use probes instead.
- OCI labels (`org.opencontainers.image.source`, `.revision`, `.version`).

## Examples
Node + pnpm (pnpm.io/docker: Node image for every stage, pnpm copied from the official pnpm image):
```dockerfile
# syntax=docker/dockerfile:<x.y.z>
FROM node:<x.y.z>-slim AS base
# same pnpm version as "packageManager" in package.json
COPY --from=ghcr.io/pnpm/pnpm:<x.y.z> /opt/pnpm /opt/pnpm
RUN for bin in pnpm pn pnpx pnx; do ln -s "/opt/pnpm/$bin" "/usr/local/bin/$bin"; done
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

FROM node:<x.y.z>-slim
ENV NODE_ENV=production
WORKDIR /app
COPY --from=prod-deps --chown=node:node /app/node_modules ./node_modules
COPY --from=build --chown=node:node /app/dist ./dist
COPY --chown=node:node package.json ./
# numeric UID of the image's "node" user
USER 1000
EXPOSE 3000
CMD ["node", "dist/main.js"]
```
- Monorepo: `pnpm deploy --filter=<app> --prod /prod/<app>` in the build stage, copy `/prod/<app>` to the runtime stage.
- No BuildKit cache in CI: use `pnpm fetch` (lockfile-only layer) then `pnpm install --offline --frozen-lockfile`.

Python + uv (uv docs "Using uv in Docker": official Python image, uv binary copied from the uv image):
```dockerfile
# syntax=docker/dockerfile:<x.y.z>
FROM python:<x.y.z>-slim-<debian> AS build
COPY --from=ghcr.io/astral-sh/uv:<x.y.z> /uv /uvx /bin/
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_NO_DEV=1 UV_PYTHON_DOWNLOADS=0
WORKDIR /app
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    uv sync --locked --no-install-project
COPY . /app
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked

# same image as the build stage: the venv points at this Python
FROM python:<x.y.z>-slim-<debian>
RUN groupadd --system --gid 999 nonroot && useradd --system --gid 999 --uid 999 --create-home nonroot
COPY --from=build --chown=nonroot:nonroot /app /app
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
USER 999
WORKDIR /app
CMD ["fastapi", "run", "--host", "0.0.0.0", "app/main.py"]
```
Django: same build; `CMD ["gunicorn", "project.wsgi", ...]` (or uvicorn/ASGI); run `collectstatic` in the build stage.
Static FE (Angular/React): build stage with Node, final stage nginx-unprivileged (or similar) serving the build output with SPA fallback.
(Fill each `<x.y.z>` with an exact, existing version: Node = `.nvmrc`, Python = `.python-version`, pnpm = `packageManager`, uv = the CI `setup-uv` version. Check that a tag exists with `docker buildx imagetools inspect <image>:<tag>`. Never invent versions.)

## Image tags (own images)
- **Semver only**: `api:1.4.2`. Dev/staging get pre-releases: `api:1.5.0-rc.1`. CI builds and pushes only for a version tag (`v1.5.0-rc.1`); PR/main builds = build + test + scan, no push.
- **Release = retag the tested rc, no rebuild**: `docker buildx imagetools create --prefer-index=false --tag <reg>/api:1.5.0 <reg>/api:1.5.0-rc.1` (same digest, so scans and signatures still apply). Code changed after the rc: cut a new rc.
- **Push each tag once**, never overwrite. Turn on tag immutability where the registry has it (ECR `IMMUTABLE`, Artifact Registry immutable tags, Docker Hub immutable tags, GitLab immutable tag rules). ACR: lock each release (`az acr repository update -n <reg> --image api:1.5.0 --write-enabled false`). GHCR has none: CI fails if `docker buildx imagetools inspect <reg>/api:<version>` already finds the tag.
- No `latest`, branch or git-sha tags. The commit SHA goes in the `org.opencontainers.image.revision` label (semver `+build` metadata is not valid in a Docker tag).
- Pushing or retagging writes to a registry: pipeline only, or with user approval (see `devops-core`).
- Multi-arch with `docker buildx build --platform linux/amd64,linux/arm64` if needed.
- Scan + SBOM + sign: see `devsecops`.

## Validate
`hadolint Dockerfile` · `docker build` · `docker run --rm` smoke test · `trivy image <img>`.

## Do not
`latest` or major-only tags (`node:24`) · re-pushing an existing tag · tool versions in `RUN` lines · run as root · secrets in `ARG`/`ENV`/layers · `ADD` remote URLs · `apt-get upgrade` in image · copy whole context before installing deps · shell-form CMD for the main process.
