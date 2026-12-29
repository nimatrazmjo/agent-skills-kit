---
name: github-actions
description: GitHub Actions workflow best practices and security hardening — least-privilege permissions, third-party actions pinned by commit SHA, pinned runner images, OIDC to cloud, safe pull_request_target and untrusted input handling, environments with approvals, caching, matrices, reusable workflows, concurrency, semver image releases, actionlint/zizmor. Use when writing, changing, or reviewing .github/workflows/*.yml or composite action.yml files.
---

# GitHub Actions

CI folder layout: read `references/structure.md`. Pinning policy + Renovate: skill `renovate`.

## Security (must)
- Top-level `permissions: {}` or `contents: read`; grant more per job only (`id-token: write` for OIDC, `packages: write`, `pull-requests: write`).
- Third-party actions (anything outside `actions/*`): pin the **full commit SHA** with the release as comment: `uses: astral-sh/setup-uv@<40-char-sha> # vX.Y.Z`. A tag can be moved to other code; a SHA can't.
- GitHub's own `actions/*`: exact release tag `actions/checkout@vX.Y.Z`. Never `@v7` or `@main`.
- Look up, never invent: `gh release view -R <owner/repo> --json tagName`, then `gh api repos/<owner/repo>/commits/<tag> --jq .sha` (resolves annotated tags too). Renovate updates SHA and comment together.
- Review an action before adding it and limit allowed actions in the repo/org settings. A SHA pin does not cover what the action itself downloads or calls.
- Pin the runner image: `runs-on: ubuntu-24.04`, never `ubuntu-latest` (it moves to new OS versions). Move up on purpose: Renovate proposes `ubuntu-26.04` (GA 2026-09). actionlint 1.7.12 doesn't know that label yet, so when you switch, list it in `.github/actionlint.yaml` under `self-hosted-runner: labels:`.
- Cloud auth via OIDC (`aws-actions/configure-aws-credentials`, `azure/login`, `google-github-actions/auth` with workload identity) — no long-lived keys in secrets. Restrict the cloud trust to repo + branch/environment.
- `pull_request_target` / `workflow_run`: only if necessary; never check out or run PR head code in them (they have secrets and write token). Since 2026-12-02 public repos block `pull_request_target` unless an Actions event policy allows it (ask before adding one). `actions/checkout` v7+ also refuses fork PR code in these triggers; never set `allow-unsafe-pr-checkout` to get around it.
- Untrusted input (`github.event.pull_request.title`, `head_ref`, issue body, etc.): never interpolate `${{ }}` directly into `run:`; pass via `env:` and quote `"$VAR"`.
- `actions/checkout` with `persist-credentials: false` unless the job pushes.
- Secrets: scope to `environment:`; never `echo` them; avoid passing to third-party actions you don't trust.

## Structure
- Triggers explicit: `on: pull_request`, `push: branches: [main]`, `workflow_dispatch`; `paths:` filters in monorepos.
- `concurrency`: cancel superseded runs on PRs only, never a running deploy or release. Use block style: `${{ }}` inside a `{ }` flow map is invalid YAML.
  ```yaml
  concurrency:
    group: ${{ github.workflow }}-${{ github.ref }}
    cancel-in-progress: ${{ github.event_name == 'pull_request' }}
  ```
- `timeout-minutes` on every job.
- Cache via setup actions: `pnpm/action-setup` + `actions/setup-node` with `cache: pnpm`; `astral-sh/setup-uv` with `enable-cache: true`; or `actions/cache`.
- Reusable workflows (`workflow_call`) / composite actions for shared steps across repos.
- Deploy jobs use `environment: production` with required reviewers and branch protection rules.
- Images: push only for version tags (`on: push: tags: ['v*']`): `v1.5.0-rc.1` → `api:1.5.0-rc.1`; `v1.5.0` retags the tested rc (see `docker`). Build once, deploy the same image version to each environment.

## Example
```yaml
name: ci
on:
  pull_request:
  push: { branches: [main] }
permissions: { contents: read }
concurrency:
  group: ci-${{ github.ref }}
  cancel-in-progress: ${{ github.event_name == 'pull_request' }}
jobs:
  test:
    runs-on: ubuntu-24.04
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@vX.Y.Z
        with: { persist-credentials: false }
      - uses: pnpm/action-setup@<sha> # vX.Y.Z (reads packageManager)
      - uses: actions/setup-node@vX.Y.Z
        with: { node-version-file: .nvmrc, cache: pnpm }
      - run: pnpm install --frozen-lockfile
      - run: pnpm typecheck && pnpm lint && pnpm test
  python:
    runs-on: ubuntu-24.04
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@vX.Y.Z
        with: { persist-credentials: false }
      - uses: astral-sh/setup-uv@<sha> # vX.Y.Z
        with: { version: "X.Y.Z", enable-cache: true }
      - run: uv sync --locked
      - run: uv run ruff format --check . && uv run ruff check . && uv run mypy . && uv run pytest
```
(Replace each `X.Y.Z` and `<sha>` with the current release and its commit; never invent a version. Node comes from `.nvmrc`, pnpm from `packageManager`.)

`.github/zizmor.yml`: SHA pins for third parties, exact tags for `actions/*`:
```yaml
rules:
  unpinned-uses:
    config:
      policies:
        "actions/*": ref-pin
        "*": hash-pin
```

## Validate
`actionlint` · `zizmor .` (reads `.github/zizmor.yml`) · run on a branch / `workflow_dispatch` before relying on it.

## Do not
`@vN` / `@main` action refs · tag refs for third-party actions · `ubuntu-latest` or other `*-latest` runners · `permissions: write-all` · secrets in `run:` echo · `${{ github.event.* }}` inside `run:` · checkout PR head in `pull_request_target` · long-lived cloud keys · self-hosted runners on public repos.
