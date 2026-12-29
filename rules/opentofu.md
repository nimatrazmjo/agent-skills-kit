---
name: opentofu
stack: opentofu
scope: file
globs: **/*.tf, **/*.tofu, **/*.tfvars, **/*.tftest.hcl
description: OpenTofu hard rules.
---

# OpenTofu rules
Details: load skills `opentofu` + `terraform` + `devops-core`. All Terraform rules apply with `tofu`.

MUST
- Follow the folder layout in skill `terraform` `references/structure.md`.
- Check `tofu version`; use OpenTofu-only features (state encryption, `.tofu` files, newer language features) only when the version supports them.
- State encryption: keep what exists; add or change only when asked, never while `terraform` still reads the state. If enabled: document key rotation/fallback; no literal passphrase or key in code.
- Commit the OpenTofu `.terraform.lock.hcl` (registry.opentofu.org hashes).
- Migration from Terraform: back up state; `tofu plan` must be a no-op before switching CI.

NEVER
- `tofu apply/destroy/import/state *` without user approval.
- `tofu test` without user approval unless every `run` is `command = plan` or providers are mocked.
- OpenTofu-only syntax in `.tf` files that Terraform still reads.
