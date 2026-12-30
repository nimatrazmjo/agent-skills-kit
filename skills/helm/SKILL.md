---
name: helm
description: Helm (v4, legacy v3) chart authoring and usage — chart structure, values design with values.schema.json, _helpers.tpl naming/labels, templates best practices, dependencies and Chart.lock, per-environment values, helm lint/template/test, diff before upgrade. Use when writing, changing, or reviewing a Helm chart (Chart.yaml) or Helm release values.
---

# Helm (v4)

Run `helm version` first. Helm 4 for new work. Helm 3 is legacy (bug fixes ended 2026-09, security fixes end 2027-02-10): keep existing pipelines working, tell the user, upgrade only when asked. Charts stay `apiVersion: v2`. Older than 4.3.3 / 3.22.2 (December 2026 security releases): warn the user.

Folder layout: read `references/structure.md`.

Workload content rules (probes, resources, securityContext, labels) come from `kubernetes`. This skill covers packaging.

## Chart structure
Full tree and dependency rules: `references/structure.md`.
- Chart `version` bumps on any chart change; `appVersion` = app release.
- Dependencies in `Chart.yaml` with pinned versions; commit `Chart.lock`.
- Publish to OCI registries: `helm registry login`, `helm push <chart>.tgz oci://...`, sign the artifact (`devsecops`).
- `crds/` is installed once and never upgraded or deleted by Helm: manage CRD upgrades separately.

## Values
- camelCase keys, nested by component (`image.repository`, `image.tag`, `resources`, `ingress.enabled`).
- Every value used in templates exists in `values.yaml` with a comment. Validate with `values.schema.json`.
- Per environment: `values-dev.yaml`, `values-prod.yaml` — only overrides. No secrets in values files (use external secrets / SOPS via helm-secrets if team uses it).
- `image.tag` defaults to `.Chart.AppVersion` (= own image semver, e.g. `1.4.2`). Third-party images in values at exact tags (Renovate `helm-values` manager).

## Templates
- Names and labels from helpers: `{{ include "api.fullname" . }}`, `{{ include "api.labels" . | nindent 4 }}` (standard `app.kubernetes.io/*` + `helm.sh/chart`).
- `matchLabels` and Service selectors use `api.selectorLabels` (name + instance only), never `api.labels` (chart/app version). Selectors are immutable and `fullname` changes replace resources: keep both as they are on released charts.
- `toYaml ... | nindent N` for blocks (resources, securityContext, tolerations).
- `required "msg" .Values.x` for mandatory values; `default` for optional.
- Feature toggles with `{{- if .Values.ingress.enabled }}`.
- Config change -> rollout: `checksum/config: {{ include (print $.Template.BasePath "/configmap.yaml") . | sha256sum }}` annotation.
- Keep logic small; no complex templating that hides the resulting YAML.

## Validate (read-only)
- `Chart.lock` present: `helm dependency build <chart>` first.
- Lint and template with every `values-<env>.yaml`, not only prod; turn feature toggles on via `ci/*-values.yaml`.
- Changing a chart: render the base branch and yours with the same values, diff, summarize the differences in the PR.
`helm lint deploy/charts/api -f deploy/charts/api/values-prod.yaml` · `helm template api deploy/charts/api -f deploy/charts/api/values-prod.yaml --kube-version <cluster x.y.z> | kubeconform -strict` (CRD schemas: see `kubernetes`) · `helm diff upgrade ...` (helm-diff plugin) before any upgrade · chart-testing `ct lint` in CI.
`helm upgrade --install` / `uninstall` / `rollback` / `test` (runs pods), and `helm get values` (may print secrets): only with approval (see `devops-core`), use `--rollback-on-failure --wait --timeout <d>`.
v3 -> v4: `--atomic` is now `--rollback-on-failure`, `--force` is `--force-replace` (old names deprecated; on v3 use the old ones); new releases default to server-side apply (field conflicts surface as errors); post-renderers must be plugins; `helm registry login` takes the registry domain only (no `oci://`, no path).

## Do not
Secrets in values · unpinned dependencies · hard-coded namespace in templates (use `.Release.Namespace`) · `latest` / major-only image tags · editing a released chart without bumping `version` · `helm install` from laptop to prod outside the pipeline.
