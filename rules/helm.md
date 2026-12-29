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
- Follow the folder layout in skill `helm` `references/structure.md`; one template file per kind.
- Helm 4 (`--rollback-on-failure`, not `--atomic`); v3 only in existing pipelines.
- `apiVersion: v2`; bump chart `version` on every change; pinned dependencies + committed `Chart.lock`.
- Every value documented in `values.yaml` and typed in `values.schema.json`; per-env files contain overrides only.
- Names/labels from `_helpers.tpl`; `toYaml | nindent`; `required` for mandatory values; `.Release.Namespace`.
- Config checksum annotation to roll pods on config change.
- `image.tag` default `.Chart.AppVersion` (semver); third-party images at exact tags.
- Validate: `helm lint`, `helm template | kubeconform`, `helm diff upgrade` before upgrades.

NEVER
- Secrets in values files; `latest` / major-only image tags; hard-coded namespaces.
- `helm install/upgrade/uninstall/rollback` on a real cluster without user approval.
