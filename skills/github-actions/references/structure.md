# CI folder structure (GitHub Actions; same idea for GitLab/Azure)

```
.github/
  workflows/
    ci.yml                             # PR + main: lint, typecheck, test, build (path filters per app)
    cd-<app>.yml                       # build image, scan, sign, deploy via environments
    security.yml                       # CodeQL / scheduled scans
    reusable-node.yml  reusable-python.yml  reusable-docker.yml   # on: workflow_call
  actions/
    setup-pnpm/action.yml              # composite actions for repeated steps
  zizmor.yml                           # unpinned-uses: ref-pin (team pins exact tags)
  CODEOWNERS
renovate.json                          # repo root; see skill `renovate`
```
- Monorepo: one CI workflow with `paths:` filters or a matrix over changed apps; deploy workflows per app.
- Shared logic in reusable workflows/composite actions, not copy-paste.
- GitLab: `.gitlab-ci.yml` + `.gitlab/ci/<area>.yml` via `include:local`. Azure: `azure-pipelines.yml` + `.azure-pipelines/templates/{steps,jobs,stages}/`.
