---
name: gitlab-ci
stack: gitlab-ci
scope: file
globs: .gitlab-ci.yml, **/*.gitlab-ci.yml, .gitlab/ci/**/*.yml, .gitlab/ci/**/*.yaml
description: GitLab CI hard rules.
---

# GitLab CI rules
Details: load skills `gitlab-ci` + `devsecops`; pinning: `renovate`.

MUST
- Shared jobs in `.gitlab/ci/<area>.yml` via `include:local`; no copy-paste between pipelines.
- `rules:` (not `only/except`); `workflow: rules:` to avoid duplicate pipelines (keep a `$CI_COMMIT_TAG` rule) and `rules:` on every job (none = no MR pipelines); `needs:` for DAG (`needs: []` when none).
- `include`/components pinned to exact versions (never `@~latest`); job images at exact tags; `interruptible` (`false` on deploy/release jobs), `timeout`, `resource_group` on deploys.
- Protected `v*` tags; prod secrets environment-scoped. Cloud auth via `id_tokens:` OIDC; secrets as protected + masked variables or external secrets.
- Cache keyed on lock files; artifacts with `expire_in`; deploy the built artifact to protected environments; own images semver only (final = retagged rc).
- Security gates fail on CRITICAL/HIGH (GitLab scan templates alone don't). Validate with CI Lint.

NEVER
- `CI_JOB_JWT*`; secrets in YAML; unprotected secret variables; rebuilding for prod; `latest` / major-only images.
