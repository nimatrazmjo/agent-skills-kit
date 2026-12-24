---
name: kubernetes
description: Kubernetes manifest best practices — Deployments with requests/limits, probes, securityContext (restricted Pod Security Standard), labels, ConfigMap/Secret, Service/Ingress/Gateway, HPA, PodDisruptionBudget, NetworkPolicy, Kustomize overlays, kubeconform/kube-linter validation. Use when writing, changing, or reviewing Kubernetes YAML or kustomization files, or debugging workloads.
---

# Kubernetes

Folder layout (Kustomize base/overlays/cluster): read `references/structure.md`.

Check: target cluster version, packaging (raw YAML / Kustomize / Helm -> use `helm` skill), GitOps (`argocd`), ingress controller or Gateway API, secret approach.

## Workload checklist (every Deployment/StatefulSet)
- Labels: `app.kubernetes.io/name`, `/instance`, `/version`, `/component`, `/part-of`, `/managed-by`. Selector uses a stable subset (never `version`).
- `replicas >= 2` for prod + `PodDisruptionBudget` + `topologySpreadConstraints` (zone/node).
- `resources.requests` cpu+memory always; memory `limits`; CPU limit only if the team policy wants it (CPU limits can cause throttling).
- Probes: `readinessProbe` (traffic), `livenessProbe` (restart; don't point at dependencies), `startupProbe` for slow starts.
- Image at an exact version tag: own images semver (`api:1.4.2`), third-party exact (`redis:7.4.12`); never `latest` or major-only; `imagePullPolicy` default. Third-party tags: Renovate (`kubernetes` manager needs file patterns, see `renovate`); own tags: release flow.
- Graceful shutdown: app handles SIGTERM; `terminationGracePeriodSeconds` fits drain time.
- Config: ConfigMap; secrets from External Secrets / Sealed Secrets / CSI driver — no plain Secrets committed to Git.
- Dedicated `ServiceAccount`; `automountServiceAccountToken: false` unless API access needed; RBAC Role (namespaced) with minimum verbs.

## Security context (Pod Security Standard "restricted")
```yaml
securityContext:            # pod
  runAsNonRoot: true
  seccompProfile: { type: RuntimeDefault }
containers:
- name: api
  securityContext:
    allowPrivilegeEscalation: false
    readOnlyRootFilesystem: true
    capabilities: { drop: ["ALL"] }
```
Label namespaces `pod-security.kubernetes.io/enforce: restricted` where possible. Writable paths via `emptyDir`.

## Networking
- `Service` ClusterIP by default. Ingress or Gateway API (`HTTPRoute`) per cluster standard; TLS via cert-manager.
- Default-deny `NetworkPolicy` per namespace, then allow needed flows.

## Scaling
- `HorizontalPodAutoscaler` (autoscaling/v2) on CPU/memory or custom metrics; requests must be set.

## Kustomize layout
Full tree and dependency rules: `references/structure.md`.

## Validate (read-only, no approval needed)
`kubectl kustomize deploy/k8s/overlays/dev | kubeconform -strict -summary` · `kube-linter lint` / `checkov -d deploy/k8s` · `kubectl diff -k ...` (against cluster, read-only).
Apply/delete: only with approval (see `devops-core`), and prefer GitOps.

## Debug order
`kubectl get pods` -> `describe pod` (events) -> `logs --previous` -> check probes/resources/image pull/config -> `get events --sort-by=.lastTimestamp`.

## Do not
`latest` / major-only image tags · no requests · privileged/root containers · `hostPath`/`hostNetwork` for apps · Secrets in Git · liveness probe on DB dependency · `kubectl edit` in prod (drift) · default ServiceAccount with extra RBAC · cluster-admin bindings for apps.
