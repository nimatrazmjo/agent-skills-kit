# Terraform / OpenTofu folder structure

```
infra/
  modules/                           # reusable, versioned, no provider/backends config
    network/  main.tf variables.tf outputs.tf versions.tf README.md  tests/*.tftest.hcl  examples/
    database/ ...
    service/  ...
  live/  (or envs/)                  # root modules = one state each
    dev/
      network/   main.tf backend.tf providers.tf versions.tf terraform.tfvars
      data/      ...
      app/       ...
    staging/ ...
    prod/    ...
    global/                          # account/org-wide: IAM, DNS zones, state buckets (bootstrap)
  policies/                          # OPA/Checkov custom policies (optional)
  .tflint.hcl  .checkov.yaml
```
- Root module per environment x blast-radius area (`network`, `data`, `app`); small states; read other states via `terraform_remote_state` or data sources/SSM outputs, not copy-paste. Prefer data sources/SSM: `terraform_remote_state` needs read access to the whole state, secrets included.
- Root modules contain only module calls, backend, providers, and env values; resources live in `modules/`.
- Large/shared modules: separate repo with tags; consume via `?ref=vX.Y.Z` or registry version.
- Standard file names inside every module: `main.tf`, `variables.tf`, `outputs.tf`, `versions.tf`, `locals.tf`, `data.tf`.
- OpenTofu: same layout; `.tofu` files only for OpenTofu-specific overrides.
