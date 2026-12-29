---
name: gitlab-ci
description: GitLab CI/CD best practices — .gitlab-ci.yml structure, rules (not only/except), needs for DAG pipelines, workflow rules, include and CI/CD components pinned by version, caching vs artifacts, environments with protected deploys, id_tokens OIDC for cloud auth, protected/masked variables. Use when writing, changing, or reviewing .gitlab-ci.yml, .gitlab/ci/*.yml or GitLab pipeline templates.
---

# GitLab CI/CD

CI folder layout: read `references/structure.md`. Pinning policy + Renovate: skill `renovate`.

## Structure
- `stages:` explicit; jobs use `needs:` to build a DAG (jobs with no deps: `needs: []` so they start immediately).
- `rules:` for conditions — `only/except` are legacy. Top-level `workflow: rules:` to avoid duplicate branch + MR pipelines:
  ```yaml
  workflow:
    rules:
      - if: $CI_PIPELINE_SOURCE == "merge_request_event"
      - if: $CI_COMMIT_BRANCH && $CI_OPEN_MERGE_REQUESTS
        when: never
      - if: $CI_COMMIT_BRANCH
      - if: $CI_COMMIT_TAG   # without this, tag pipelines (releases, prod deploy) never start
  ```
- `rules: changes:` for monorepo path filtering.
- Reuse: `include:` (local/project/template) and **CI/CD components** pinned to an exact version (`component: $CI_SERVER_FQDN/group/comp/name@1.2.0`; never `@~latest`, `@1` or a branch), `extends:` / YAML anchors / `!reference` for shared bits.
- Pin what you include: `include:project` with `ref:` (release tag or commit SHA), `include:remote` with `integrity:`. A SHA is the only immutable component ref; use it for components you don't control.
- `default:` for shared `image`, `interruptible: true`, `retry` (on `runner_system_failure` etc.). Deploy and release jobs inherit `interruptible`: set `interruptible: false` on them, or a new pipeline can cancel a deploy halfway.
- `timeout:` on long jobs. `resource_group:` on deploy jobs to serialize.

## Cache vs artifacts
- `cache:` for dependencies, keyed on the lock file: `key: { files: [pnpm-lock.yaml] }`, `paths: [.pnpm-store]` (`pnpm config set store-dir .pnpm-store`); uv: `uv.lock`.
- `artifacts:` for build outputs passed to later jobs, with `expire_in`. Reports (`junit`, `coverage_report`, `sast`) for MR widgets.

## Security
- Cloud auth with `id_tokens:` (OIDC) and a cloud trust scoped to project id + ref/environment. `CI_JOB_JWT*` were removed in 17.0.
- Job token: keep the project's CI/CD job token allowlist enabled; add only the projects that need access.
- Variables: **protected** (only on protected branches/tags) + **masked** for secrets; or external secrets (Vault, cloud secret managers).
- Job `image:` / `services:` at exact version tags (`node:<x.y.z>-slim`), never `latest` or major-only; Renovate updates them. Don't run untrusted fork MR pipelines with secrets.
- Use GitLab's security templates/components (SAST, secret detection, dependency/container scanning) or `devsecops` tools.

## Environments and deploy
```yaml
deploy_prod:
  stage: deploy
  environment: { name: production, url: https://app.example.com }
  resource_group: production
  interruptible: false
  rules:
    - if: $CI_COMMIT_TAG =~ /^v\d+\.\d+\.\d+$/   # final releases only; rc tags deploy to staging
      when: manual
  needs: [release_image]
  script: ['./deploy.sh "${CI_COMMIT_TAG#v}"']
```
Protected environments + approvals for prod. Deploy the image version built and tested earlier (final tag = retagged rc, see `docker`), not a rebuild.

## Validate
CI Lint in the UI / API (`/api/v4/projects/:id/ci/lint`), or `glab ci lint` · pipeline editor visualization · run on a branch first.

## Do not
`only/except` in new code · unpinned components/includes from other projects · secrets in `.gitlab-ci.yml` · unprotected secret variables · rebuilding for prod · `when: always` deploys without rules · `latest` / major-only images · `@~latest` components.
