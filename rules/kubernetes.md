---
name: kubernetes
stack: kubernetes
scope: evidence
globs: **/*.yaml, **/*.yml
description: Kubernetes manifest hard rules.
---

# Kubernetes rules
Details: load skills `kubernetes` + `devops-core`.

MUST
- Follow the folder layout in skill `kubernetes` `references/structure.md`: `base/`, `overlays/<env>/`, `cluster/`; one file per kind.
- `app.kubernetes.io/*` labels; selectors without `version`.
- Images at exact version tags (own images semver).
- Requests for cpu+memory, memory limit; readiness + liveness (+ startup) probes.
- Restricted security context: `runAsNonRoot`, `seccompProfile: RuntimeDefault`, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem`, drop `ALL` capabilities.
- Prod: replicas >= 2, PodDisruptionBudget, topology spread; default-deny NetworkPolicy.
- Dedicated ServiceAccount, minimal RBAC; secrets via External/Sealed Secrets.
- Validate: `kubectl kustomize ... | kubeconform -strict`, `kube-linter`/`checkov`, `kubectl diff`.

NEVER
- `latest` / major-only image tags; privileged/root containers; `hostPath`/`hostNetwork` for apps; plain Secrets in Git.
- `kubectl apply/delete/edit/patch/scale` on a real cluster without user approval (show context first).
