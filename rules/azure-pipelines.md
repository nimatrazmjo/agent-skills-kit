---
name: azure-pipelines
stack: azure-pipelines
scope: file
globs: **/azure-pipelines*.yml, **/azure-pipelines*.yaml, .azure-pipelines/**/*.yml, .azuredevops/**/*.yml
description: Azure Pipelines hard rules.
---

# Azure Pipelines rules
Details: load skills `azure-pipelines` + `devsecops`.

MUST
- Templates in `.azure-pipelines/templates/{steps,jobs,stages}/`.
- YAML pipelines; reuse via templates with typed `parameters`; template repos pinned to a ref.
- Deploy only in `deployment` jobs with `environment:` approvals/checks.
- Service connections with workload identity federation; secrets from Key Vault-linked variable groups.
- Build once, publish artifact, deploy the same artifact; `Cache@2` on lock files; `timeoutInMinutes`.
- Security gates fail on CRITICAL/HIGH.

NEVER
- New Classic pipelines; secrets in YAML or plain variables; service principal secrets when federation is available.
