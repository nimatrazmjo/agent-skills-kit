---
name: opentofu
description: OpenTofu (tofu CLI) — same IaC baseline as Terraform plus OpenTofu-specific features (state and plan encryption, .tofu files, registry differences, version-gated language features) and migration from Terraform. Use when the project uses OpenTofu (tofu commands, *.tofu files, registry.opentofu.org in lock file) or is migrating Terraform to OpenTofu.
---

# OpenTofu

Folder layout: same as `terraform` skill `references/structure.md`.

**Apply every rule in the `terraform` skill** (layout, pinning, state, style, validation, plan review, approval). Replace `terraform` with `tofu` in commands. This file lists only differences. If `terraform` is not installed, say so and stop: these differences alone are not enough.

First: `tofu version` and the team's `required_version`. Version numbers in the `terraform` skill are Terraform's: never copy its `required_version` (it rejects every OpenTofu release); use the team's `tofu` version. Use a feature only if the version supports it — check https://opentofu.org/docs for the version in use.

## Differences to use
- **State + plan encryption** (1.7+): `terraform { encryption { ... } }` with a key provider (e.g. AWS KMS, GCP KMS, PBKDF2 passphrase) encrypts state and plan files client-side, in addition to backend encryption. Losing the key = losing state. Existing state: enable with an `unencrypted` method as `fallback`, apply, then remove it and set `enforced = true`. `terraform_remote_state` on encrypted state needs `remote_state_data_sources` in the `encryption` block. Plan key rotation (old key as `fallback`).
- **`.tofu` files**: OpenTofu reads `*.tofu` in addition to `*.tf`; when both `x.tf` and `x.tofu` exist it uses the `.tofu` one. Use `.tofu` only for OpenTofu-only syntax in modules that must stay Terraform-compatible.
- **Registry**: providers/modules resolve from `registry.opentofu.org`; lock file hashes differ from Terraform's — run `tofu init` and commit the new `.terraform.lock.hcl`.
- **Other language features** (e.g. early variable evaluation in backend/module sources, provider `for_each`, `-exclude`) exist in newer releases — verify in the docs for your version before using.

- **S3 backend locking**: `use_lockfile = true` preferred; DynamoDB locking is still supported (not deprecated as in Terraform).

## Not available
HCP Terraform-only features (Stacks, Sentinel, HCP run tasks). Use the team's CI or a TACOS (Spacelift, env0, Scalr, Atlantis) instead.

## Migration from Terraform
1. Check Terraform version compatibility in the OpenTofu migration guide.
2. Back up state. `tofu init` (re-download providers), `tofu plan` must show **no changes**.
3. Only after a no-op plan: switch CI to `tofu`; then consider encryption.
4. Don't use OpenTofu-only features until no tool still runs `terraform` on the same state.

## Validate
`tofu fmt -check -recursive` · `tofu validate` · `tflint` · `checkov`/`trivy config` · `tofu plan -out=tfplan`.
`tofu test` creates real resources by default: approval needed unless every `run` is `command = plan` or providers are mocked.
