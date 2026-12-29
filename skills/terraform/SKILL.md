---
name: terraform
description: Terraform best practices — repo and module layout, remote state with locking, environments, provider/module version pinning, variables and outputs, naming and tagging, for_each over count, moved/import blocks, fmt/validate/tflint/checkov, terraform test, plan review. Use when writing, changing, or reviewing Terraform (*.tf) code or running Terraform workflows. For OpenTofu projects use opentofu.
---

# Terraform

Folder layout (modules/ + live/<env>/<area> root modules): read `references/structure.md`.

Also install HashiCorp's official skills for deeper guidance: `hashicorp/agent-skills` (Claude Code: `claude plugin marketplace add hashicorp/agent-skills`, then `claude plugin install terraform@hashicorp`; others: `npx skills add hashicorp/agent-skills`). This skill holds the team baseline.
For OpenTofu projects use the `opentofu` skill (same rules + differences).

## Layout
Full tree and dependency rules: `references/structure.md`. New repos only; existing repos keep their layout (no restructuring or state moves unless asked).
- One root module (state) per environment and per blast-radius area (network, data, app). Small states.
- Standard file names: `main.tf`, `variables.tf`, `outputs.tf`, `versions.tf`, `providers.tf`, `locals.tf`, `data.tf`.
- Workspaces only for identical short-lived copies; separate directories for real environments.

## Versions
```hcl
terraform {
  required_version = "~> 1.17"           # match the team's version
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 6.0" }  # existing project: keep its major
  }
}
```
Commit `.terraform.lock.hcl`. Pin module versions (`version = "x.y.z"` or `?ref=vX.Y.Z` for git).

## State
- Remote backend with locking and encryption (S3 with `use_lockfile = true`; DynamoDB locking is deprecated; azurerm, gcs, HCP Terraform). Never commit `*.tfstate`.
- State access restricted; state may contain secrets.
- Refactors: `moved {}` blocks instead of `state mv`; adopt existing resources with `import {}` blocks; `removed {}` to forget without destroy.

## Code style
- `snake_case` names; resource name describes role, not type (`aws_s3_bucket.logs`, not `bucket1`).
- `for_each` over maps/sets (stable keys) instead of `count` for collections; `count` only for 0/1 toggles.
- Every variable: `type`, `description`, `validation {}` where useful; `sensitive = true` for secrets; no default for required env-specific values.
- Outputs: description; `sensitive` where needed.
- Tags via provider `default_tags` (AWS) or a `local.tags` merged everywhere.
- `lifecycle { prevent_destroy = true }` on stateful critical resources (DBs, buckets with data).
- No hard-coded IDs/regions/account numbers; use variables and data sources.
- Secrets: read from secret manager via data source or ephemeral resources (1.10+) with write-only arguments (1.11+); never in `.tfvars` committed.

## Validate (no approval needed)
Per affected root module, not the repo root. A `modules/` change affects every env that uses it.
```
terraform fmt -recursive -check
tflint --recursive
checkov -d .   (or trivy config .)
terraform -chdir=<root> init && terraform -chdir=<root> validate
terraform -chdir=<root> plan -out=tfplan   # needs credentials
```
- No credentials: `init -backend=false` + `validate` only (`plan` fails after it on backend projects); report that plan was skipped.
- `plan` changes no infrastructure but runs provider code and `external` data sources: never plan untrusted PRs with privileged credentials (CI: read-only OIDC role).
- Saved plans and `show -json` output hold sensitive values in plaintext: gitignore `tfplan` / `*.tfplan`, never commit or publish them, restrict CI artifacts.
`terraform test` is **not** read-only by default: `run` blocks default to `command = apply` and create real resources. No approval needed only when every `run` uses `command = plan` or all providers are mocked (`mock_provider`); check the `*.tftest.hcl` files first, otherwise ask.

Review the plan: count of add/change/destroy; flag every `destroy` and `-/+ replace` to the user with the reason.

## Apply
Only via CI/CD with approval, or with explicit user approval in this conversation (see `devops-core`). Apply the saved plan file (`terraform apply tfplan`), never `-auto-approve` by hand. Also ask first: `init -migrate-state`/`-force-copy` (rewrite remote state), and `output -json`/`-raw`, `show -json`, `state pull` (print sensitive values).

## Do not
Local state for shared infra · unpinned providers/modules · `count` with lists that change order · secrets in tfvars/outputs · huge single state · `terraform state rm`/`taint` as first fix · editing resources in console · `-target` as normal workflow.
