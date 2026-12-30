---
name: github-actions
description: GitHub Actions workflow best practices and security hardening — least-privilege permissions, third-party actions pinned by commit SHA, pinned runner images, OIDC to cloud, safe pull_request_target and untrusted input handling, environments with approvals, caching, matrices, reusable workflows, concurrency, semver image releases, action lockfiles, actionlint/zizmor. Use when writing, changing, or reviewing .github/workflows/*.yml or composite action.yml files.
---

# GitHub Actions

CI folder layout: read `references/structure.md`. Pinning policy + Renovate: skill `renovate`.

## Security (must)
- Top-level `permissions: {}` or `contents: read`; grant more per job only (`id-token: write` for OIDC, `packages: write`, `pull-requests: write`).
- Third-party actions (anything outside `actions/*`): pin the **full commit SHA** with the release as comment: `uses: astral-sh/setup-uv@<40-char-sha> # vX.Y.Z`. A tag can be moved to other code; a SHA can't.
- GitHub's own `actions/*`: exact release tag `actions/checkout@vX.Y.Z`. Never `@v7` or `@main`.
- Look up, never invent: `gh release view -R <owner/repo> --json tagName`, then `gh api repos/<owner/repo>/commits/<tag> --jq .sha` (resolves annotated tags too). Renovate updates SHA and comment together.
- Review an action before adding it and limit allowed actions in the repo/org settings. A SHA pin does not cover what the action itself downloads or calls.
- If `.github/workflows/actions.lock` exists (action lockfiles, GA 2026-10): run `gh actions-lock` after any `uses:` change, never edit it by hand, and check Renovate/Dependabot PRs include the lock diff. Adopting lockfiles: ask.
- Pin the runner image: `runs-on: ubuntu-24.04`, never `ubuntu-latest` (it moves to new OS versions). Move up on purpose: Renovate proposes `ubuntu-26.04` (GA 2026-09). actionlint 1.7.12 doesn't know that label yet, so when you switch, list it in `.github/actionlint.yaml` under `self-hosted-runner: labels:`.
- Cloud auth via OIDC (`aws-actions/configure-aws-credentials`, `azure/login`, `google-github-actions/auth` with workload identity) — no long-lived keys in secrets. Restrict the cloud trust to repo + branch/environment.
- OIDC `sub` format varies: repos created, renamed or transferred after 2026-07-15 default to `repo:OWNER@<owner-id>/REPO@<repo-id>:...`. Read the repo's OIDC setting or a real token's claim before writing AWS/Azure/GCP trust; never wildcard around a mismatch.
- `pull_request_target` / `workflow_run`: only if necessary; never check out or run PR head code in them (they have secrets and write token). Since 2026-12-02 public repos block `pull_request_target` unless an Actions event policy allows it (ask before adding one). `actions/checkout` v7+ also refuses fork PR code in these triggers; never set `allow-unsafe-pr-checkout` to get around it.
- Untrusted input (`github.event.pull_request.title`, `head_ref`, issue body, etc.): never interpolate `${{ }}` directly into `run:`; pass via `env:` and quote `"$VAR"`.
- `actions/checkout` with `persist-credentials: false` unless the job pushes.
- Secrets: scope to `environment:`; never `echo` them; avoid passing to third-party actions you don't trust. Reusable workflows get named `secrets:`, not `secrets: inherit`.
- Release, publish and deploy jobs: no dependency or build caches (a poisoned cache from a less trusted run ends up in the artifact; zizmor `cache-poisoning`).
- Artifacts downloaded in a `workflow_run` job are untrusted data: never execute them; validate before use.
- Never go green by weakening the pipeline: no added `continue-on-error`, `|| true`, skip `if:` or dropped gate. Fix the cause or ask.

## Structure
- Triggers explicit: `on: pull_request`, `push: branches: [main]`, `workflow_dispatch`.
- Monorepo path filtering: a workflow skipped by `paths:` leaves its required checks Pending and blocks merge. For required checks, always trigger, detect changes in a job, and require one gate job:
  ```yaml
  ci-ok:
    needs: [changes, test]
    if: always()
    runs-on: ubuntu-24.04
    timeout-minutes: 5
    steps:
      - if: contains(needs.*.result, 'failure') || contains(needs.*.result, 'cancelled')
        run: exit 1
  ```
- `defaults: { run: { shell: bash } }` at workflow level: explicit `bash` adds `pipefail`, the implicit default doesn't.
- `concurrency`: cancel superseded runs on PRs only, never a running deploy or release. Use block style: `${{ }}` inside a `{ }` flow map is invalid YAML.
  ```yaml
  concurrency:
    group: ${{ github.workflow }}-${{ github.ref }}
    cancel-in-progress: ${{ github.event_name == 'pull_request' }}
  ```
- `timeout-minutes` on every job.
- Cache (CI jobs only, see Security) via setup actions: `pnpm/action-setup` + `actions/setup-node` with `cache: pnpm`; `astral-sh/setup-uv` with `enable-cache: true`; or `actions/cache`.
- Reusable workflows (`workflow_call`) / composite actions for shared steps across repos.
- Deploy jobs use `environment: production` with required reviewers and branch protection rules.
- Images: push only for version tags (`on: push: tags: ['v*']`): `v1.5.0-rc.1` → `api:1.5.0-rc.1`; `v1.5.0` retags the tested rc (see `docker`). Build once, deploy the same image version to each environment. Workflow: `references/release.md`.

## Example
```yaml
name: ci
on:
  pull_request:
  push: { branches: [main] }
permissions: { contents: read }
defaults: { run: { shell: bash } }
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
`actionlint` · `zizmor .` (reads `.github/zizmor.yml`).
Then run it for real: open a PR (ask before pushing), `gh run watch`, report the run URL. `workflow_dispatch` works only once the file is on the default branch. State that tag/deploy paths are untested.

## Do not
`@vN` / `@main` action refs · tag refs for third-party actions · `ubuntu-latest` or other `*-latest` runners · `permissions: write-all` · secrets in `run:` echo · `${{ github.event.* }}` inside `run:` · checkout PR head in `pull_request_target` · long-lived cloud keys · self-hosted runners on public repos.
