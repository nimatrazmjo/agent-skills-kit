# CI folder structure (GitLab)

```
.gitlab-ci.yml                         # stages, workflow rules, include
.gitlab/
  ci/
    <area>.yml                         # jobs per app/area, via include:local
    templates.yml                      # hidden jobs (.name) used with extends
  CODEOWNERS
renovate.json                          # repo root; see skill `renovate`
```
- Monorepo: one file per app with `rules: changes:`.
- Shared logic across repos: CI/CD components, not copy-paste.
