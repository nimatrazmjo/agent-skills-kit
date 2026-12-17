---
name: argocd
stack: argocd
scope: evidence
globs: **/*.yaml, **/*.yml
description: Argo CD / GitOps hard rules.
---

# Argo CD rules
Details: load skills `argocd` + `kubernetes` + `devops-core`.

MUST
- Follow the GitOps layout in skill `argocd` `references/structure.md`.
- Config repo separate from app source; Git is the source of truth.
- Apps in a team `AppProject` with restricted `sourceRepos`/`destinations`.
- `targetRevision` pinned per environment (tag/commit for prod); sync waves for ordering; `PreSync` hooks for migrations.
- Secrets via External/Sealed Secrets/SOPS; image updates by committing the semver tag (rc to dev/staging, final to prod via PR).
- Validate: render + `kubeconform`, `argocd app diff`.

NEVER
- Apps in the `default` project; `targetRevision: HEAD` for prod; plain Secrets in Git; broad `ignoreDifferences`.
- Manual `kubectl` changes to managed resources; `argocd app sync/delete/rollback` without user approval.
