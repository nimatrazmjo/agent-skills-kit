# Kubernetes (Kustomize) folder structure

```
deploy/k8s/
  base/
    <app>/
      kustomization.yaml
      deployment.yaml  service.yaml  httproute.yaml  serviceaccount.yaml  hpa.yaml  pdb.yaml  networkpolicy.yaml
  components/                        # optional reusable Kustomize components (e.g. otel-sidecar, ingress-tls)
  overlays/
    dev/      kustomization.yaml  patches/  (replicas unless HPA, resources, image tags, config)
    staging/  ...
    prod/     ...
  cluster/                           # cluster-scoped: namespaces, RBAC, CRDs, policies (separate ownership)
```
- Config: `configMapGenerator` in base (hash suffix rolls pods on change), not a plain `configmap.yaml`. Common labels: `labels:`, not the deprecated `commonLabels` (it writes into selectors). Existing repo: keep its setup unless asked.
- With an HPA, no `replicas:` in base or overlays.
- One file per resource kind; file name = kind in kebab-case.
- Overlays contain only differences (patches, `images:`, `replicas:`, `configMapGenerator` literals); no full copies of base.
- Secrets never in this tree as plain `Secret`; use ExternalSecret/SealedSecret manifests.
- If the app is packaged with Helm, use `deploy/charts/` instead (see helm), not both for the same app.
