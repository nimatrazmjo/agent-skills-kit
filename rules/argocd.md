---
name: argocd
stack: argocd
scope: evidence
globs: **/*.yaml, **/*.yml
description: Argo CD / GitOps hard rules.
---

# Argo CD rules
Details: load skills `argocd` + `kubernetes` + `devops-core` + `devsecops`; pinning: `renovate`.

MUST
- Follow the GitOps layout in skill `argocd` `references/structure.md`.
- Config repo separate from app source (or a dir with its own write access); Git is the source of truth.
- Apps in a team `AppProject` with restricted `sourceRepos`/`destinations` (no `argocd` namespace, no wildcards).
- One directory per env on `main` (no branch per env); prod may pin a tag/commit; sync waves order within one app (across apps: see skill); `PreSync` hooks for migrations.
- Secrets via External/Sealed Secrets/SOPS; image updates by committing the semver tag (rc to dev/staging, final to prod via PR).
- Validate: render + `kubeconform`, `argocd app diff`.

NEVER
- Apps in the `default` project; `targetRevision: HEAD` for prod; plain Secrets in Git; broad `ignoreDifferences`.
- Cascade delete or `prune` of prod resources without checking what gets removed.
- Manual `kubectl` changes to managed resources; `argocd app sync/delete/rollback` without user approval.
