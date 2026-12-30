---
name: docker
description: Dockerfile and container image best practices — multi-stage builds, small base images pinned to exact version tags, layer caching, non-root user, .dockerignore, BuildKit secrets and cache mounts, health checks, hadolint, semver image tags with registry tag immutability. Use when writing, changing, or reviewing a Dockerfile or building/publishing images.
---

# Docker (Dockerfile + images)

Pinning policy and Renovate config: skill `renovate`.

## Dockerfile rules
- **Multi-stage**: build stage has toolchain; final stage has only runtime + artifacts.
- **Base image**: official/verified, minimal (`-slim`, `alpine` only if musl is OK, distroless for compiled/runtime-only). **Exact version tag** (`node:24.24.0-slim`, `python:3.14.11-slim-trixie`); never `latest` or major-only (`node:24`). Same for `COPY --from=<image>` and `# syntax=`. Renovate updates them. Tags are mutable: for release builds prefer `tag@sha256:<digest>` on `FROM`, `COPY --from` and `# syntax=` (Renovate updates existing digests; `pinDigests` adds missing ones).
- Same runtime version everywhere: Node tag = `.nvmrc`, Python tag = `.python-version`, pnpm image = `packageManager`.
- No tool versions inside `RUN` lines (`npm i -g x@1.2.3`, `curl .../v1.2.3/...`): Renovate can't update them. Copy the tool from a pinned image with `COPY --from` instead.
- **Cache order**: copy dependency manifests first (`package.json` + `pnpm-lock.yaml`, `pyproject.toml` + `uv.lock`), install with frozen/locked flags, then copy source.
- **BuildKit**: `# syntax=docker/dockerfile:<x.y.z>`; cache mounts for package managers; secrets with `--mount=type=secret` — never `ARG`/`ENV` for secrets (they persist in image metadata).
- **Non-root**: create/use a user; `USER` with a numeric UID (`USER 1000`) before `CMD`, so Kubernetes `runAsNonRoot` can verify it. Keep app files root-owned (no `--chown` to the runtime user), so the app cannot rewrite its code; give it ownership only of directories it must write (uploads, cache, `/tmp`), and list them so Kubernetes `readOnlyRootFilesystem` can mount them.
- **One process** per container; exec-form `ENTRYPOINT`/`CMD` (`["node","dist/main.js"]`) so signals reach the process. Exec form is not enough: PID 1 gets no default signal action, so the app needs a SIGTERM handler (NestJS `app.enableShutdownHooks()`) or an init (`docker run --init`, Compose `init: true`, tini).
- `COPY` not `ADD` (unless extracting a local tar). Explicit `WORKDIR`.
- Clean package caches in the same `RUN` (`apt-get install --no-install-recommends ... && rm -rf /var/lib/apt/lists/*`).
- `.dockerignore`: `.git`, `node_modules`, `.venv`, build output, `.env*`, secrets, tests if not needed.
- `HEALTHCHECK` for plain Docker/Compose; on Kubernetes use probes instead.
- OCI labels (`org.opencontainers.image.source`, `.revision`, `.version`).

## Examples
Before writing a Dockerfile read `references/examples.md`: Node + pnpm (incl. monorepo), Python + uv, Django, static frontend.

## Image tags and releases (own images)
Existing repo: keep its tag and release scheme unless asked to change it. New pipeline: semver tags, pushed once, release = retag the tested rc. Before writing or changing a build/publish pipeline read `references/release.md`.
- Pushing or retagging writes to a registry: pipeline only, or with user approval (see `devops-core`).

## Validate
`hadolint Dockerfile` · `docker build` · `docker run --rm` smoke test · `trivy image --severity CRITICAL,HIGH --exit-code 1 <img>` (without `--exit-code` it passes on findings).
- Base-image CVEs: move to a newer base tag, rebuild with `--pull --no-cache`, or use a smaller base. Still failing (e.g. no fix yet): report it. No `apt-get upgrade`; ask before `--ignore-unfixed` or a `.trivyignore`.
- hadolint DL3008 (unpinned apt packages): follow the repo's policy; to ignore it, list it under `ignored:` in `.hadolint.yaml`.

## Do not
`latest` or major-only tags (`node:24`) · re-pushing an existing tag · tool versions in `RUN` lines · run as root · secrets in `ARG`/`ENV`/layers · `ADD` remote URLs · `apt-get upgrade` in image · copy whole context before installing deps · shell-form CMD for the main process.
