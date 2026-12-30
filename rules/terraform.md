---
name: terraform
stack: terraform
scope: file
globs: **/*.tf, **/*.tfvars, **/*.tftest.hcl
description: Terraform hard rules.
---

# Terraform rules
Details: load skills `terraform` + `devops-core` (+ cloud skill). Official extras: hashicorp/agent-skills.

MUST
- New repos: layout in skill `terraform` `references/structure.md` (`modules/` + `live/<env>/<area>/`). Existing repos: keep their layout; no restructuring unless asked.
- Pin `required_version`, providers (`~>`), and module versions; commit `.terraform.lock.hcl`.
- Remote state with locking + encryption; one state per environment/blast radius.
- `for_each` with stable keys; typed + described variables with `validation`; `sensitive = true` for secrets.
- `moved`/`import`/`removed` blocks instead of state commands; `prevent_destroy` on stateful resources.
- Tags via `default_tags`/`local.tags`.
- Validate: `terraform fmt -check -recursive`, `validate`, `tflint`, `checkov`/`trivy config`, `plan -out`. Explain every destroy/replace.

NEVER
- `terraform test` without user approval unless every `run` is `command = plan` or providers are mocked (default creates real resources).
- `apply`, `destroy`, `import`, `state rm/mv`, `-auto-approve` without user approval.
- Local state for shared infra; secrets in tfvars/outputs; `count` over changing lists; `-target` as routine.
