---
name: devops-core
description: Tool-neutral DevOps rules — safety gates for real environments, plan-before-apply, environments and promotion, secrets, least privilege, pinning, immutability, rollback. Use for any deploy, release, production, infrastructure or pipeline task, together with the DevOps tool skill (docker, kubernetes, helm, terraform, opentofu, ansible, CI/CD, cloud, observability).
---

# DevOps Core

## Safety gates (hard rules)
Never run these against a real (non-local) environment without the user's explicit "yes" in this conversation, after showing the exact command and target:
- `terraform/tofu apply|destroy|import|state rm|state mv`, `-auto-approve`
- `terraform/tofu test` (run blocks default to apply: real resources), `refresh`
- `kubectl apply|delete|edit|patch|scale|rollout restart|drain`, `helm install|upgrade|uninstall|rollback`
- `ansible-playbook` without `--check`, ad-hoc `ansible`, `ansible-pull`
- database migrations (`alembic upgrade`, `prisma migrate deploy`, `manage.py migrate`, ...)
- printing secret values (`kubectl get secret -o yaml`, `aws secretsmanager get-secret-value`, `az keyvault secret show`, `gcloud secrets versions access`, app settings, access tokens, `terraform output -json`/`state pull`, `helm get values`, `docker compose config`): they land in the transcript
- pushing release tags, triggering pipelines, `kubectl exec/cp/debug`, `bq` writes
- `argocd app sync|delete`, cloud CLI create/delete/update (`aws`, `az`, `gcloud`)
- `docker push`, `docker system prune`, deleting volumes
Allowed without asking: read-only commands (`plan`, `validate`, `lint`, `template`, `diff`, `--check`, `get`, `describe`, `logs`), unless they print secrets. `--check` still runs tasks marked `check_mode: false`: look for them first.
The guard hook reads command lines only (not scripts, `make`, package scripts): these rules apply there too.
Always print the current context first: `kubectl config current-context`, `terraform workspace show`, cloud account/subscription/project.

## Workflow
1. Read existing setup (versions, modules, pipelines) and follow it.
2. Change in code (IaC/manifests/pipelines), never by hand in the console. Hand changes = drift.
3. Validate locally: format + lint + validate + plan/template/diff.
4. Show the plan/diff to the user. Explain destroys/replacements explicitly.
5. Apply through the pipeline (or with explicit approval), lowest environment first: dev -> staging -> prod.

## Environments
- Same code, different config per environment (tfvars, Helm values, Kustomize overlays, pipeline variables).
- Promote the same artifact (image version, chart version, module version) between environments; never rebuild for prod. Images: `X.Y.Z-rc.N` to dev/staging, then the tested rc retagged as `X.Y.Z` to prod (see `docker`).
- Prod changes need review + approval gate in CI/CD.

## Secrets
- Never in Git, images, logs, or plan output. Use a secret manager (AWS Secrets Manager / Azure Key Vault / GCP Secret Manager / Vault) or sealed/external secrets for Kubernetes.
- CI authenticates to cloud with OIDC / workload identity federation, not long-lived keys.
- Mark sensitive values (`sensitive = true`, `no_log: true`, masked CI variables).

## Least privilege
- Separate identities per pipeline/environment; scope roles to the minimum resources and actions.
- No `*:*` policies, no cluster-admin for apps, no Owner/Editor for CI.

## Pinning and reproducibility (team policy; details + renovate.json: skill `renovate`)
- Third-party images: exact version tags (`node:24.24.0-slim`); never `latest` or major-only (`node:24`).
- Own images: semver only (`api:1.4.2`; pre-release `1.5.0-rc.1` for dev/staging); each tag pushed once; registry tag immutability on.
- CI: pinned runner image (`ubuntu-24.04`, never `*-latest`); `actions/*` at exact tags (`@vX.Y.Z`); every third-party action at a full commit SHA with the version as a comment (`uses: owner/action@<40-char-sha> # vX.Y.Z`): tags can be moved (trivy-action, March 2026); Azure tasks at full version; GitLab components at exact versions.
- Runtimes exact and equal everywhere: `.nvmrc` / `.python-version` = image tags = CI.
- Providers, modules, charts, collections: version constraints + committed lock files (`.terraform.lock.hcl`, `Chart.lock`, `requirements.yml` versions).
- Updates arrive only as Renovate PRs reviewed by a human; never automerge.

## Operability
- Every deploy is reversible: know the rollback command/path before rollout.
- Tag/label everything: `app`, `env`, `owner`, `cost-center`, `managed-by`.
- Health checks, resource limits, logs/metrics/traces (see `observability`).

## Output for every DevOps change
Files changed · validation commands run + results · plan/diff summary (adds/changes/destroys) · rollback path · commands that still need user approval.
