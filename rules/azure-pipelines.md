---
name: azure-pipelines
stack: azure-pipelines
scope: file
globs: **/azure-pipelines*.yml, **/azure-pipelines*.yaml, .azure-pipelines/**/*.yml, .azuredevops/**/*.yml
description: Azure Pipelines hard rules.
---

# Azure Pipelines rules
Details: load skills `azure-pipelines` + `devsecops`; pinning: `renovate`.

MUST
- Templates in `.azure-pipelines/templates/{steps,jobs,stages}/`.
- YAML pipelines; reuse via templates with typed `parameters`; template repos pinned to a release tag.
- `vmImage` pinned (`ubuntu-24.04`); tasks at full version (`AzureCLI@2.x.y`, from the task log's `Version` line).
- Deploy only in `deployment` jobs with `environment:` approvals/checks; deploy stages have a branch condition and never run for PRs. Branch control/approval checks on service connections and variable groups too.
- Azure Repos Git ignores YAML `pr:`; PR validation = build validation branch policy.
- Service connections with workload identity federation; secrets from Key Vault-linked variable groups.
- Build once, publish artifact, deploy the same artifact; `Cache` task on lock files; `timeoutInMinutes`.
- Security gates fail on CRITICAL/HIGH.

NEVER
- New Classic pipelines; secrets in YAML or plain variables; service principal secrets when federation is available.
- `ubuntu-latest`; major-only task refs (`AzureCLI@2`); `az pipelines run` as "validation".
