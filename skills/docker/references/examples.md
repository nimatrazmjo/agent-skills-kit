# Dockerfile examples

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
COPY --from=prod-deps /app/node_modules ./node_modules
COPY --from=build /app/dist ./dist
COPY package.json ./
# app files stay root-owned (read-only to the app); numeric UID of the image's "node" user
USER 1000
EXPOSE 3000
CMD ["node", "dist/main.js"]
```
- Monorepo: `pnpm deploy --filter=<app> --prod /prod/<app>` in the build stage, copy `/prod/<app>` to the runtime stage. pnpm < 12.2 also needs `injectWorkspacePackages: true` or `pnpm deploy --legacy`.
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
COPY --from=build /app /app
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
USER 999
WORKDIR /app
CMD ["fastapi", "run", "--host", "0.0.0.0", "app/main.py"]
```
Django: same build; `CMD ["gunicorn", "project.wsgi", ...]` (or uvicorn/ASGI); run `collectstatic` in the build stage.
Static FE (Angular/React): build stage with Node, final stage nginx-unprivileged (or similar) serving the build output with SPA fallback.
(Fill each `<x.y.z>` with an exact, existing version: Node = `.nvmrc`, Python = `.python-version`, pnpm = `packageManager`, uv = the CI `setup-uv` version. Check that a tag exists with `docker buildx imagetools inspect <image>:<tag>`. Never invent versions.)
