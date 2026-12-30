# CI folder structure (GitHub Actions)

```
.github/
  workflows/
    ci.yml                             # PR + main: lint, typecheck, test, build (change detection per app)
    cd-<app>.yml                       # build image, scan, sign, deploy via environments
    security.yml                       # CodeQL / scheduled scans
    reusable-node.yml  reusable-python.yml  reusable-docker.yml   # on: workflow_call
  actions/
    setup-pnpm/action.yml              # composite actions for repeated steps
  zizmor.yml                           # actions/* by tag, everything else by SHA
  CODEOWNERS
renovate.json                          # repo root; see skill `renovate`
```
- Monorepo: one CI workflow with change detection or a matrix over changed apps (required checks: gate job, see SKILL.md); deploy workflows per app.
- Shared logic in reusable workflows/composite actions, not copy-paste.
