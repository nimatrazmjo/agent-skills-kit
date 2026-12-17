---
name: helm
description: Helm chart authoring and usage — chart structure, values design with values.schema.json, _helpers.tpl naming/labels, templates best practices, dependencies and Chart.lock, per-environment values, helm lint/template/test, diff before upgrade. Use when writing, changing, or reviewing a Helm chart (Chart.yaml) or Helm release values.
---

# Helm (v3)

Workload content rules (probes, resources, securityContext, labels) come from `kubernetes`. This skill covers packaging.

## Chart structure
```
charts/api/
  Chart.yaml            # apiVersion: v2, name, version (chart SemVer), appVersion
  values.yaml           # documented defaults, safe for dev
  values.schema.json    # JSON Schema: types, required, enums
  templates/_helpers.tpl
  templates/{deployment,service,ingress,hpa,pdb,serviceaccount,networkpolicy}.yaml
  templates/NOTES.txt
  templates/tests/test-connection.yaml
```
- Chart `version` bumps on any chart change; `appVersion` = app release.
- Dependencies in `Chart.yaml` with pinned versions; commit `Chart.lock`.

## Values
- camelCase keys, nested by component (`image.repository`, `image.tag`, `resources`, `ingress.enabled`).
- Every value used in templates exists in `values.yaml` with a comment. Validate with `values.schema.json`.
- Per environment: `values-dev.yaml`, `values-prod.yaml` — only overrides. No secrets in values files (use external secrets / SOPS via helm-secrets if team uses it).
- `image.tag` defaults to `.Chart.AppVersion`; support `image.digest`.

## Templates
- Names and labels from helpers: `{{ include "api.fullname" . }}`, `{{ include "api.labels" . | nindent 4 }}` (standard `app.kubernetes.io/*` + `helm.sh/chart`).
- `toYaml ... | nindent N` for blocks (resources, securityContext, tolerations).
- `required "msg" .Values.x` for mandatory values; `default` for optional.
- Feature toggles with `{{- if .Values.ingress.enabled }}`.
- Config change -> rollout: `checksum/config: {{ include (print $.Template.BasePath "/configmap.yaml") . | sha256sum }}` annotation.
- Keep logic small; no complex templating that hides the resulting YAML.

## Validate (read-only)
`helm lint charts/api -f values-prod.yaml` · `helm template api charts/api -f values-prod.yaml | kubeconform -strict` · `helm diff upgrade ...` (helm-diff plugin) before any upgrade · chart-testing `ct lint` in CI.
`helm upgrade --install` / `uninstall` / `rollback`: only with approval (see `devops-core`), use `--atomic --wait` (or `--rollback-on-failure` on newer Helm) and `--timeout`.

## Do not
Secrets in values · unpinned dependencies · hard-coded namespace in templates (use `.Release.Namespace`) · `latest` image default · editing a released chart without bumping `version` · `helm install` from laptop to prod outside the pipeline.
