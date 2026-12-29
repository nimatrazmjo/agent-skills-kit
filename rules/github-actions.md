---
name: github-actions
stack: github-actions
scope: file
globs: .github/workflows/*.yml, .github/workflows/*.yaml, .github/actions/**/action.yml, .github/actions/**/action.yaml
description: GitHub Actions workflow hard rules.
---

# GitHub Actions rules
Details: load skills `github-actions` + `devsecops`; pinning: `renovate`.

MUST
- Follow the CI layout in skill `github-actions` `references/structure.md`; shared steps in reusable workflows/composite actions.
- `permissions:` read-only at top; grant per job only what is needed.
- Third-party actions pinned to a commit SHA (`@<sha> # vX.Y.Z`); `actions/*` to exact release tags. Look up, never invent. `runs-on` pinned (`ubuntu-24.04`).
- Images pushed only for version tags, semver only (`1.5.0-rc.1`; final = retagged rc); never re-push a tag.
- Cloud auth via OIDC; `persist-credentials: false` on checkout; `timeout-minutes` on every job.
- Untrusted event data passed through `env:` and quoted, never `${{ }}` inside `run:`.
- pnpm (`pnpm install --frozen-lockfile`) and uv (`uv sync --locked`); caching in CI jobs, never in release/publish/deploy jobs.
- Security gates fail on CRITICAL/HIGH; deploy jobs use protected `environment:`.
- Lockfile present (`.github/workflows/actions.lock`): `gh actions-lock` after `uses:` changes.
- Validate with `actionlint` and `zizmor` (`.github/zizmor.yml`: `actions/*` `ref-pin`, `*` `hash-pin`).

NEVER
- `@vN` / `@main` action refs; tag refs for third-party actions; `ubuntu-latest`; `permissions: write-all`; long-lived cloud keys; echoing secrets; `secrets: inherit`; `continue-on-error` / `|| true` / skips to go green.
- Checking out/running PR code in `pull_request_target`; self-hosted runners on public repos.
