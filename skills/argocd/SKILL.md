---
name: argocd
description: Argo CD GitOps best practices — separate config repo, Application and ApplicationSet design, app-of-apps bootstrap, AppProjects for RBAC boundaries, sync policies (automated, prune, selfHeal), sync waves and hooks, image update flow, secrets in GitOps. Use when writing, changing, or reviewing Argo CD Application/ApplicationSet/AppProject manifests or designing a GitOps repo.
---

# Argo CD (GitOps)

GitOps repo layout: read `references/structure.md`.

Manifests themselves follow `kubernetes` / `helm`. This skill covers delivery.

## Repos
- **Separate config repo** (or separate dir with separate write access) from app source: CI updates image tags there without build loops; commit access to app code != deploy access.
- Layout: `references/structure.md`.
- Git is the source of truth: no `kubectl apply`/`edit` to managed resources (selfHeal will revert, and drift hides changes).

## Applications
- **AppProject** per team: restrict `sourceRepos`, `destinations` (cluster + namespace), allowed cluster-scoped kinds. Never put apps in `default` project. A team project must not allow the `argocd` namespace or wildcard destinations (creating Applications there is admin escalation).
- Restrict RBAC (`argocd-rbac-cm`, least privilege) and, once SSO works, disable the local `admin` user (ask first).
- Few apps / bootstrap: **app-of-apps**. Many apps / many clusters / environments: **ApplicationSet** (git directory, list, cluster, matrix generators).
- One directory per env on `main`, not a branch per env. `targetRevision: main`, or a tag/commit where prod must not follow `main`; never `HEAD` for prod. Helm charts pinned to chart version.
- Sync policy (non-prod): `automated: { prune: true, selfHeal: true }`; prod: automated with prune after team agreement, or manual sync with approval.
- `syncOptions`: `CreateNamespace=true` (if allowed), `ServerSideApply=true` for large CRDs, `PruneLast=true` when ordering matters.
- **Sync waves** (`argocd.argoproj.io/sync-wave: "-1"`) order resources inside one Application: namespaces/CRDs -> infra -> apps. Across Applications: app-of-apps needs the Application health check restored in `argocd-cm` (else waves don't wait); ApplicationSet-generated apps ignore waves (use `RollingSync` progressive syncs, Beta, which disables their auto-sync). See `references/structure.md`.
- `PreSync` hooks for DB migrations (Job with `hook-delete-policy`). PreSync can't use a Secret/ConfigMap/ServiceAccount first created during Sync: create it earlier (PreSync with a lower wave, or another app).
- `ignoreDifferences` only for fields mutated by controllers, narrowly scoped, with `syncOptions: [RespectIgnoreDifferences=true]` or sync still overwrites them. For HPA replicas, better omit `replicas` from the manifest.

## Deletion and privilege
- The app-of-apps root (or ApplicationSet) can create any Application: admin-only write access to its path. If an ApplicationSet templates `project`, only admins may control the generator source.
- The `resources-finalizer.argocd.argoproj.io` finalizer makes deleting an Application delete its live resources. With ApplicationSets, set `syncPolicy.preserveResourcesOnDeletion: true` for prod, and check what `prune` or a generator change would remove before merging.

## Image updates
Release CI commits the new semver tag to the config repo: `X.Y.Z-rc.N` to dev/staging, `X.Y.Z` (the retagged rc) to prod via reviewed PR. Or Argo CD Image Updater (1.x is configured with `ImageUpdater` resources, not the old Application annotations) with git write-back and the `semver` strategy. Never `latest` or git-sha tags.

## Secrets
External Secrets Operator / Sealed Secrets / SOPS (via plugin). No plain Secrets in Git.

## Promotion
dev auto-sync from main; staging/prod via PR changing the overlay/values (reviewed). Same image promoted: prod's `X.Y.Z` is the tested rc retagged, not a rebuild.

## Validate (read-only)
`kubectl kustomize` / `helm template` + `kubeconform` on the rendered output · `argocd app diff <app>` · `argocd app get <app>` · `argocd appset generate <file>` (shows the Applications it would create).
`argocd app sync|delete|rollback` and `appset`/`proj` writes: only with approval (see `devops-core`).

## Do not
Apps in `default` project · manual `kubectl` changes on managed resources · `targetRevision: HEAD` for prod · plain Secrets in Git · CI pushing to the same repo it builds from (loop) · broad `ignoreDifferences`.
