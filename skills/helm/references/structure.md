# Helm folder structure

```
deploy/charts/
  <app>/
    Chart.yaml  Chart.lock  values.yaml  values.schema.json  README.md
    values-dev.yaml  values-staging.yaml  values-prod.yaml   # or keep env values in the GitOps repo
    templates/
      _helpers.tpl
      deployment.yaml  service.yaml  serviceaccount.yaml  httproute.yaml  ingress.yaml  hpa.yaml  pdb.yaml  networkpolicy.yaml  configmap.yaml
      NOTES.txt
      tests/test-connection.yaml
    ci/  ct-values.yaml               # chart-testing inputs
  library/                            # optional library chart with shared helpers (type: library)
```
- One template file per resource kind; helpers only in `_helpers.tpl` (or `_<topic>.tpl`).
- Env-specific values live either next to the chart or in the GitOps repo — pick one per org and keep it consistent.
- Shared charts across repos: publish to an OCI registry, consume by pinned version.
