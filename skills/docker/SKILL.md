---
name: docker
description: Dockerfile and container image best practices — multi-stage builds, small pinned base images, layer caching, non-root user, .dockerignore, BuildKit secrets and cache mounts, health checks, hadolint, image tagging. Use when writing, changing, or reviewing a Dockerfile or building/publishing images.
---

# Docker (Dockerfile + images)

## Dockerfile rules
- **Multi-stage**: build stage has toolchain; final stage has only runtime + artifacts.
- **Base image**: official/verified, minimal (`-slim`, `alpine` only if musl is OK, distroless for compiled/runtime-only). Pin a version tag; pin digest (`image:tag@sha256:...`) for prod reproducibility, updated by Renovate/Dependabot.
- **Cache order**: copy dependency manifests first, install, then copy source.
- **BuildKit**: `# syntax=docker/dockerfile:1`; cache mounts for package managers; secrets with `--mount=type=secret` — never `ARG`/`ENV` for secrets (they persist in image metadata).
- **Non-root**: create/use a user, `USER` before `CMD`. Files owned by root, read-only where possible.
- **One process** per container; exec-form `ENTRYPOINT`/`CMD` (`["node","dist/main.js"]`) so signals reach the process.
- `COPY` not `ADD` (unless extracting a local tar). Explicit `WORKDIR`.
- Clean package caches in the same `RUN` (`apt-get install --no-install-recommends ... && rm -rf /var/lib/apt/lists/*`).
- `.dockerignore`: `.git`, `node_modules`, `.venv`, build output, `.env*`, secrets, tests if not needed.
- `HEALTHCHECK` for plain Docker/Compose; on Kubernetes use probes instead.
- OCI labels (`org.opencontainers.image.source`, `.revision`, `.version`).

## Examples
Node:
```dockerfile
# syntax=docker/dockerfile:1
FROM node:22-slim AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN --mount=type=cache,target=/root/.npm npm ci
COPY . .
RUN npm run build && npm prune --omit=dev

FROM node:22-slim
ENV NODE_ENV=production
WORKDIR /app
COPY --from=build --chown=node:node /app/node_modules ./node_modules
COPY --from=build --chown=node:node /app/dist ./dist
USER node
EXPOSE 3000
CMD ["node", "dist/main.js"]
```
Python:
```dockerfile
# syntax=docker/dockerfile:1
FROM python:3.12-slim AS build
WORKDIR /app
ENV PIP_NO_CACHE_DIR=1
COPY requirements.txt .
RUN python -m venv /venv && /venv/bin/pip install -r requirements.txt

FROM python:3.12-slim
ENV PATH=/venv/bin:$PATH PYTHONUNBUFFERED=1
RUN useradd --create-home --uid 10001 app
COPY --from=build /venv /venv
WORKDIR /app
COPY --chown=app:app . .
USER app
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```
Static FE (Angular/React): build stage with Node, final stage nginx-unprivileged (or similar) serving the build output with SPA fallback.
(Version numbers above are examples — match the project's runtime version.)

## Images
- Tags: immutable `git-sha` (+ semver on release). Never deploy `latest`. Deploy by digest when possible.
- Multi-arch with `docker buildx build --platform linux/amd64,linux/arm64` if needed.
- Scan + SBOM + sign: see `devsecops`.

## Validate
`hadolint Dockerfile` · `docker build` · `docker run --rm` smoke test · `trivy image <img>`.

## Do not
`latest` base or deploy tag · run as root · secrets in `ARG`/`ENV`/layers · `ADD` remote URLs · `apt-get upgrade` in image · copy whole context before installing deps · shell-form CMD for the main process.
