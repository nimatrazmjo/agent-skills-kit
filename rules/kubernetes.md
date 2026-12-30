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
- Requests for cpu+memory, memory limit; readiness + liveness (+ startup) probes on endpoints the app really has (workers without HTTP may omit).
- Restricted security context (`runAsNonRoot`, `seccompProfile: RuntimeDefault`, `allowPrivilegeEscalation: false`, drop `ALL` capabilities) plus `readOnlyRootFilesystem`.
- Prod: replicas (HPA: `minReplicas`) >= 2, PodDisruptionBudget, topology spread; default-deny NetworkPolicy with DNS egress allowed. No `replicas` where an HPA scales. New routing: Gateway API, not `ingress-nginx` (retired).
- Dedicated ServiceAccount, minimal RBAC; secrets via External/Sealed Secrets.
- Validate every affected overlay: `kubectl kustomize ... | kubeconform -strict` (set cluster version and CRD schema location) and `| kube-linter lint -` (or `checkov`), `kubectl diff`.

NEVER
- `latest` / major-only image tags; privileged/root containers; `hostPath`/`hostNetwork` for apps; plain Secrets in Git.
- `kubectl apply/delete/edit/patch/scale` on a real cluster without user approval (show context first).
