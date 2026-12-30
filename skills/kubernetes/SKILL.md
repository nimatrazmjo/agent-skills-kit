---
name: kubernetes
description: Kubernetes manifest best practices — Deployments with requests/limits, probes, securityContext (restricted Pod Security Standard), labels, ConfigMap/Secret, Service/Ingress/Gateway, HPA, PodDisruptionBudget, NetworkPolicy, Kustomize overlays, kubeconform/kube-linter validation. Use when writing, changing, or reviewing Kubernetes YAML or kustomization files, or debugging workloads.
---

# Kubernetes

Folder layout (Kustomize base/overlays/cluster): read `references/structure.md`.

Check: target cluster version, packaging (raw YAML / Kustomize / Helm -> use `helm` skill), GitOps (`argocd`), ingress controller or Gateway API, secret approach.

## Workload checklist (every Deployment/StatefulSet)
- Job/CronJob: `backoffLimit`, `activeDeadlineSeconds`, `concurrencyPolicy`. Sidecars: native form (`initContainers` with `restartPolicy: Always`).
- Labels: `app.kubernetes.io/name`, `/instance`, `/version`, `/component`, `/part-of`, `/managed-by`. Selector uses a stable subset (never `version`). Selectors are immutable: never change them on a live workload. Kustomize: `labels:` (`includeSelectors: false`, the default), not `commonLabels`; converting an existing `commonLabels` must keep the same selectors (`includeSelectors: true`).
- `replicas >= 2` for prod (with an HPA: `minReplicas >= 2`) + `PodDisruptionBudget` (`unhealthyPodEvictionPolicy: AlwaysAllow`, so broken pods don't block node drains) + `topologySpreadConstraints` (zone/node).
- `resources.requests` cpu+memory always; memory `limits`; CPU limit only if the team policy wants it (CPU limits can cause throttling).
- Probes: `readinessProbe` (traffic), `livenessProbe` (restart; don't point at dependencies), `startupProbe` for slow starts. Probe only ports/paths confirmed in the app code; workers without HTTP may omit readiness/liveness.
- Image at an exact version tag: own images semver (`api:1.4.2`), third-party exact (`redis:7.4.12`); never `latest` or major-only; `imagePullPolicy` default. Third-party tags: Renovate (`kubernetes` manager needs file patterns, see `renovate`); own tags: release flow.
- Graceful shutdown: app handles SIGTERM; `terminationGracePeriodSeconds` fits drain time. Endpoint removal races SIGTERM: for services add `lifecycle.preStop.sleep` (cluster 1.30+, needs no shell); its seconds count against the grace period.
- Config: ConfigMap; secrets from External Secrets / Sealed Secrets / CSI driver — no plain Secrets committed to Git.
- Dedicated `ServiceAccount`; `automountServiceAccountToken: false` unless API access needed; RBAC Role (namespaced) with minimum verbs.

## Security context (Pod Security Standard "restricted", plus read-only root FS)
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
- `Service` ClusterIP by default. New work: Gateway API (`HTTPRoute`). The community `ingress-nginx` controller was retired in March 2026 (no more security fixes): don't add it; plan migration where it runs. Other Ingress controllers: follow the cluster standard. TLS via cert-manager.
- Default-deny `NetworkPolicy` per namespace, then allow needed flows, including DNS egress (UDP and TCP 53 to cluster DNS) or name resolution breaks.

## Scaling
- `HorizontalPodAutoscaler` (autoscaling/v2) on CPU/memory or custom metrics; requests must be set. When an HPA owns a workload, omit `replicas` from its manifest (base and overlays), otherwise every apply/GitOps sync resets the count.
- Adding an HPA to a live workload: just deleting `replicas` under client-side apply drops it to 1 pod. Follow the k8s docs "Migrating Deployments and StatefulSets to horizontal autoscaling" first and tell the user.

## Kustomize layout
Full tree and dependency rules: `references/structure.md`.

## Validate (read-only, no approval needed)
```bash
# repeat for every overlay the change affects (base change = all of them, prod included)
kubectl kustomize deploy/k8s/overlays/<env> | kubeconform -strict -summary \
  -kubernetes-version <cluster x.y.z> \
  -schema-location default \
  -schema-location 'https://raw.githubusercontent.com/datreeio/CRDs-catalog/main/{{.Group}}/{{.ResourceKind}}_{{.ResourceAPIVersion}}.json'
kubectl kustomize deploy/k8s/overlays/<env> | kube-linter lint -   # rendered, not raw patches; or checkov
kubectl diff -k deploy/k8s/overlays/<env>   # against that env's cluster, read-only
```
The second schema location covers CRDs (`HTTPRoute`, `ExternalSecret`, `SealedSecret`).
Apply/delete: only with approval (see `devops-core`), and prefer GitOps.

## Debug order
`kubectl get pods` -> `describe pod` (events) -> `logs --previous` -> check probes/resources/image pull/config -> `get events --sort-by=.lastTimestamp`.
Multi-container: `logs <pod> -c <container>`. Distroless/read-only image: `kubectl debug -it <pod> --image=<exact tag> --target=<container>` (adds an ephemeral container: approval).

## Do not
`latest` / major-only image tags · no requests · privileged/root containers · `hostPath`/`hostNetwork` for apps · Secrets in Git · liveness probe on DB dependency · `kubectl edit` in prod (drift) · default ServiceAccount with extra RBAC · cluster-admin bindings for apps.
