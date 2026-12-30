---
name: helm
stack: helm
scope: evidence
globs: **/*.yaml, **/*.yml, **/*.tpl, **/*.txt, **/values.schema.json
description: Helm chart hard rules.
---

# Helm rules
Details: load skills `helm` + `kubernetes` + `devops-core`.

MUST
- New charts: folder layout in skill `helm` `references/structure.md`, one template file per kind, `values.schema.json`. Existing charts: keep their layout, helper names and schema status; no retrofits or template renames unless asked.
- Helm 4 (`--rollback-on-failure`, not `--atomic`); v3 only in existing pipelines.
- `apiVersion: v2`; bump chart `version` on every change; pinned dependencies + committed `Chart.lock`.
- Every value documented in `values.yaml` (and typed in the schema, where the chart has one); per-env files contain overrides only.
- Selectors use name + instance labels only (never chart/app version). Names/labels from `_helpers.tpl`; `toYaml | nindent`; `required` for mandatory values; `.Release.Namespace`.
- Config checksum annotation to roll pods on config change.
- `image.tag` default `.Chart.AppVersion` (semver); third-party images at exact tags.
- Validate: `helm lint`, `helm template | kubeconform`, `helm diff upgrade` before upgrades.

NEVER
- Secrets in values files; `latest` / major-only image tags; hard-coded namespaces.
- `helm install/upgrade/uninstall/rollback` on a real cluster without user approval.
