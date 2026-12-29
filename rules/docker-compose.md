---
name: docker-compose
stack: docker-compose
scope: file
globs: **/compose.yaml, **/compose.yml, **/compose.*.yaml, **/compose.*.yml, **/docker-compose*.yml, **/docker-compose*.yaml
description: Docker Compose hard rules.
---

# Docker Compose rules
Details: load skill `docker-compose`.

MUST
- `docker compose` (not v1 `docker-compose`); exact image tags (`postgres:17.12`); `depends_on` with `condition: service_healthy` + `healthcheck` for DBs/brokers.
- Config via `env_file: .env` (git-ignored) + committed `.env.example`; required vars as `${VAR:?msg}`.
- Postgres volume: `/var/lib/postgresql` on 18+, `/var/lib/postgresql/data` on <= 17.
- Named volumes for data; DB ports bound to `127.0.0.1`.
- Validate with `docker compose config --quiet` (plain `config` prints secrets).

NEVER
- Top-level `version:` key; real secrets in the compose file; `latest` or major-only tags.
- `docker compose down -v` (deletes data) without user approval.
