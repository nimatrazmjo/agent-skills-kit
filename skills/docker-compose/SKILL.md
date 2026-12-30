---
name: docker-compose
description: Docker Compose for local development and test stacks — compose.yaml structure, healthcheck-based depends_on, env files, volumes, profiles, override files, watch. Use when writing, changing, or reviewing compose.yaml / docker-compose.yml or setting up a local multi-service environment.
---

# Docker Compose

Scope: local dev, CI integration tests, small single-host deploys. Production on Kubernetes uses `kubernetes`/`helm` instead.

## File rules
- File name `compose.yaml` (`docker-compose.yml` still works). Use the `docker compose` plugin, not the old `docker-compose` v1 binary.
- No top-level `version:` — obsolete in the Compose Specification.
- Exact image tags (`postgres:17.12`, `redis:7.4.12`); never `latest` or major-only (`postgres:17`). Renovate updates them (skill `renovate`). Build local services from their Dockerfile (`build: ./api`).
- `depends_on` with `condition: service_healthy` + a `healthcheck` on the dependency (DB, broker). Plain `depends_on` only orders start, not readiness.
- Give app services a `healthcheck` too (else `up --wait` only checks they run). Migrations: one-shot service, app waits with `service_completed_successfully`.
- Config via `environment:` + `env_file: .env` (`.env` git-ignored; commit `.env.example`). Secrets via `secrets:` when needed.
- Named volumes for data; bind mounts only for source code in dev.
- Expose only needed ports; bind to localhost for DBs: `"127.0.0.1:5432:5432"`.
- `profiles:` for optional services (e.g. `observability`, `tools`).
- Overrides: `compose.yaml` (base) + `compose.override.yaml` (dev, auto-loaded) + `compose.ci.yaml` (`-f` explicitly).
- Single-host deploys also need `restart: unless-stopped`, `mem_limit`/`cpus`, log rotation (`logging.options`: `max-size`, `max-file`) and file-based `secrets:` for credentials.
- Hot reload: `develop.watch` (`docker compose watch`) or a bind mount.

## Example
```yaml
services:
  api:
    build: ./api
    env_file: .env
    ports: ["127.0.0.1:3000:3000"]
    depends_on:
      db: { condition: service_healthy }
      migrate: { condition: service_completed_successfully }
    healthcheck:   # an endpoint the app really has; slim images have no curl
      test: ["CMD", "node", "-e", "fetch('http://127.0.0.1:3000/health').then(r=>process.exit(r.ok?0:1),()=>process.exit(1))"]
      interval: 5s
      retries: 10
  migrate:   # one-shot: runs before api starts
    build: ./api
    env_file: .env
    command: ["node", "dist/migrate.js"]   # the project's migration command; must exist in the image
    depends_on:
      db: { condition: service_healthy }
  db:
    image: postgres:<x.y>   # exact: postgres versions are major.minor
    environment:
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:?set in .env}
    # 18+: mount the parent dir. 17 and older: /var/lib/postgresql/data
    volumes: ["db-data:/var/lib/postgresql"]
    ports: ["127.0.0.1:5432:5432"]
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -h 127.0.0.1 -U postgres"]   # TCP: the temporary init server is socket-only
      interval: 5s
      retries: 10
volumes:
  db-data:
```

Postgres volume path depends on the major. Moving an existing volume to 18+ is a data migration (dump/restore or `pg_upgrade`), not just a path edit.

## Validate
`docker compose config --quiet` · `docker compose up -d --wait` · `docker compose ps`.
Plain `config` prints interpolated `.env` / `env_file` secrets into transcripts and CI logs: keep `--quiet`.

## Do not
`version:` key · `latest` / major-only tags · real secrets in compose file · `depends_on` without health for DBs · publishing DB ports on 0.0.0.0 · `docker compose down -v` without asking (deletes volumes).
