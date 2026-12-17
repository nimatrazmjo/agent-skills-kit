---
name: argocd
description: Argo CD GitOps best practices — separate config repo, Application and ApplicationSet design, app-of-apps bootstrap, AppProjects for RBAC boundaries, sync policies (automated, prune, selfHeal), sync waves and hooks, image update flow, secrets in GitOps. Use when writing, changing, or reviewing Argo CD Application/ApplicationSet/AppProject manifests or designing a GitOps repo.
---

# Argo CD (GitOps)

Manifests themselves follow `kubernetes` / `helm`. This skill covers delivery.

## Repos
- **Separate config repo** (or separate dir with separate write access) from app source: CI updates image tags there without build loops; commit access to app code != deploy access.
- Layout example:
  ```
  bootstrap/root-app.yaml              # app-of-apps or ApplicationSet root
  projects/<team>.yaml                 # AppProject
  apps/<app>/base, apps/<app>/overlays/{dev,staging,prod}   # Kustomize or Helm values
  ```
- Git is the source of truth: no `kubectl apply`/`edit` to managed resources (selfHeal will revert, and drift hides changes).

## Applications
- **AppProject** per team: restrict `sourceRepos`, `destinations` (cluster + namespace), allowed cluster-scoped kinds. Never put apps in `default` project.
- Few apps / bootstrap: **app-of-apps**. Many apps / many clusters / environments: **ApplicationSet** (git directory, list, cluster, matrix generators).
- `targetRevision` pinned to a branch per env or tag/commit for prod; Helm charts pinned to chart version.
- Sync policy (non-prod): `automated: { prune: true, selfHeal: true }`; prod: automated with prune after team agreement, or manual sync with approval.
- `syncOptions`: `CreateNamespace=true` (if allowed), `ServerSideApply=true` for large CRDs, `PruneLast=true` when ordering matters.
- Order with **sync waves** (`argocd.argoproj.io/sync-wave: "-1"`): namespaces/CRDs -> infra -> apps. Use `PreSync` hooks for DB migrations (Job with `hook-delete-policy`).
- `ignoreDifferences` only for fields mutated by controllers (e.g. HPA-managed replicas), narrowly scoped.

## Image updates
CI builds image -> commits new tag/digest to the config repo (PR for prod), or Argo CD Image Updater with git write-back. Never point at `latest`.

## Secrets
External Secrets Operator / Sealed Secrets / SOPS (via plugin). No plain Secrets in Git.

## Promotion
dev auto-sync from main; staging/prod via PR changing the overlay/values (reviewed). Same image digest promoted.

## Validate (read-only)
`kubectl kustomize` / `helm template` + `kubeconform` on the rendered output · `argocd app diff <app>` · `argocd app get <app>`.
`argocd app sync|delete|rollback`: only with approval (see `devops-core`).

## Do not
Apps in `default` project · manual `kubectl` changes on managed resources · `targetRevision: HEAD` for prod · plain Secrets in Git · CI pushing to the same repo it builds from (loop) · broad `ignoreDifferences`.
