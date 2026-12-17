---
name: devops-core
description: Tool-neutral DevOps rules — safety gates for real environments, plan-before-apply, environments and promotion, secrets, least privilege, pinning, immutability, rollback. Use together with any DevOps skill (docker, kubernetes, helm, terraform, opentofu, ansible, CI/CD, cloud, observability).
---

# DevOps Core

## Safety gates (hard rules)
Never run these against a real (non-local) environment without the user's explicit "yes" in this conversation, after showing the exact command and target:
- `terraform/tofu apply|destroy|import|state rm|state mv`, `-auto-approve`
- `kubectl apply|delete|edit|patch|scale|rollout restart|drain`, `helm install|upgrade|uninstall|rollback`
- `ansible-playbook` without `--check`
- `argocd app sync|delete`, cloud CLI create/delete/update (`aws`, `az`, `gcloud`)
- `docker push`, `docker system prune`, deleting volumes
Allowed without asking: read-only commands (`plan`, `validate`, `lint`, `template`, `diff`, `--check`, `get`, `describe`, `logs`).
Always print the current context first: `kubectl config current-context`, `terraform workspace show`, cloud account/subscription/project.

## Workflow
1. Read existing setup (versions, modules, pipelines) and follow it.
2. Change in code (IaC/manifests/pipelines), never by hand in the console. Hand changes = drift.
3. Validate locally: format + lint + validate + plan/template/diff.
4. Show the plan/diff to the user. Explain destroys/replacements explicitly.
5. Apply through the pipeline (or with explicit approval), lowest environment first: dev -> staging -> prod.

## Environments
- Same code, different config per environment (tfvars, Helm values, Kustomize overlays, pipeline variables).
- Promote the same artifact (image digest, chart version, module version) between environments; never rebuild for prod.
- Prod changes need review + approval gate in CI/CD.

## Secrets
- Never in Git, images, logs, or plan output. Use a secret manager (AWS Secrets Manager / Azure Key Vault / GCP Secret Manager / Vault) or sealed/external secrets for Kubernetes.
- CI authenticates to cloud with OIDC / workload identity federation, not long-lived keys.
- Mark sensitive values (`sensitive = true`, `no_log: true`, masked CI variables).

## Least privilege
- Separate identities per pipeline/environment; scope roles to the minimum resources and actions.
- No `*:*` policies, no cluster-admin for apps, no Owner/Editor for CI.

## Pinning and reproducibility
- Pin versions: base images (tag + digest for prod), providers, modules, charts, actions, collections, tool versions.
- Lock files committed (`.terraform.lock.hcl`, `Chart.lock`, `requirements.yml` versions).
- Automate updates (Renovate / Dependabot) instead of floating `latest`.

## Operability
- Every deploy is reversible: know the rollback command/path before rollout.
- Tag/label everything: `app`, `env`, `owner`, `cost-center`, `managed-by`.
- Health checks, resource limits, logs/metrics/traces (see `observability`).

## Output for every DevOps change
Files changed · validation commands run + results · plan/diff summary (adds/changes/destroys) · rollback path · commands that still need user approval.
