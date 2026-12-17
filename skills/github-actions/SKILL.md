---
name: github-actions
description: GitHub Actions workflow best practices and security hardening — least-privilege permissions, actions pinned to full commit SHA, OIDC to cloud, safe pull_request_target and untrusted input handling, environments with approvals, caching, matrices, reusable workflows, concurrency, actionlint/zizmor. Use when writing, changing, or reviewing .github/workflows/*.yml.
---

# GitHub Actions

CI folder layout (incl. GitLab/Azure equivalents): read `references/structure.md`.

## Security (must)
- Top-level `permissions: {}` or `contents: read`; grant more per job only (`id-token: write` for OIDC, `packages: write`, `pull-requests: write`).
- Pin every third-party action to a **full commit SHA** with the version as comment: `uses: actions/checkout@<40-char-sha> # v4.x.y`. Renovate/Dependabot keeps them updated. Org/repo policy can enforce SHA pinning.
- Cloud auth via OIDC (`aws-actions/configure-aws-credentials`, `azure/login`, `google-github-actions/auth` with workload identity) — no long-lived keys in secrets. Restrict the cloud trust to repo + branch/environment.
- `pull_request_target` / `workflow_run`: only if necessary; never check out or run PR head code in them (they have secrets and write token).
- Untrusted input (`github.event.pull_request.title`, `head_ref`, issue body, etc.): never interpolate `${{ }}` directly into `run:`; pass via `env:` and quote `"$VAR"`.
- `actions/checkout` with `persist-credentials: false` unless the job pushes.
- Secrets: scope to `environment:`; never `echo` them; avoid passing to third-party actions you don't trust.

## Structure
- Triggers explicit: `on: pull_request`, `push: branches: [main]`, `workflow_dispatch`; `paths:` filters in monorepos.
- `concurrency: { group: ${{ github.workflow }}-${{ github.ref }}, cancel-in-progress: true }` for PR workflows (not for deploys to prod).
- `timeout-minutes` on every job.
- Cache via setup actions: `pnpm/action-setup` + `actions/setup-node` with `cache: pnpm`; `astral-sh/setup-uv` with `enable-cache: true`; or `actions/cache`.
- Reusable workflows (`workflow_call`) / composite actions for shared steps across repos.
- Deploy jobs use `environment: production` with required reviewers and branch protection rules.
- Build once, deploy the same artifact/image digest to each environment.

## Example
```yaml
name: ci
on:
  pull_request:
  push: { branches: [main] }
permissions: { contents: read }
concurrency: { group: ci-${{ github.ref }}, cancel-in-progress: true }
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@<sha> # v4
        with: { persist-credentials: false }
      - uses: pnpm/action-setup@<sha> # reads packageManager from package.json
      - uses: actions/setup-node@<sha>
        with: { node-version-file: .nvmrc, cache: pnpm }
      - run: pnpm install --frozen-lockfile
      - run: pnpm typecheck && pnpm lint && pnpm test
  python:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@<sha>
        with: { persist-credentials: false }
      - uses: astral-sh/setup-uv@<sha>
        with: { enable-cache: true }
      - run: uv sync --locked
      - run: uv run ruff format --check . && uv run ruff check . && uv run mypy . && uv run pytest
```
(Resolve `<sha>` to the real commit of the release tag; never invent a SHA.)

## Validate
`actionlint` · `zizmor .github/workflows` (security audit) · run on a branch / `workflow_dispatch` before relying on it.

## Do not
Tag/branch-pinned third-party actions (`@v4`, `@main`) in sensitive workflows · `permissions: write-all` · secrets in `run:` echo · `${{ github.event.* }}` inside `run:` · checkout PR head in `pull_request_target` · long-lived cloud keys · self-hosted runners on public repos.
