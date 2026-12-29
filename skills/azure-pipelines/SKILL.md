---
name: azure-pipelines
description: Azure DevOps YAML pipelines — stages/jobs/steps, templates and extends for reuse, deployment jobs with environments and approvals/checks, variable groups linked to Key Vault, service connections with workload identity federation, triggers and path filters, caching, artifacts. Use when writing, changing, or reviewing azure-pipelines.yml or Azure DevOps pipeline templates.
---

# Azure Pipelines (YAML)

CI folder layout: read `references/structure.md`. Pinning policy + Renovate: skill `renovate`.

YAML pipelines only; no new Classic build/release pipelines.

## Structure
```yaml
trigger:
  branches: { include: [main] }
  paths: { include: [api/*] }
pr:            # GitHub / Bitbucket repos only; Azure Repos Git ignores it (use a build validation branch policy)
  branches: { include: [main] }
pool: { vmImage: ubuntu-24.04 }   # pinned agent image, never ubuntu-latest
stages:
- stage: Build
  jobs:
  - job: build
    steps:
    - template: .azure-pipelines/templates/steps/node-build.yml
    - publish: $(Build.ArtifactStagingDirectory)
      artifact: drop
- stage: DeployDev
  dependsOn: Build
  condition: and(succeeded(), eq(variables['Build.SourceBranch'], 'refs/heads/main'), ne(variables['Build.Reason'], 'PullRequest'))
  jobs:
  - deployment: deploy
    environment: dev
    strategy:
      runOnce:
        deploy:
          steps:
          - download: current
            artifact: drop
          - template: .azure-pipelines/templates/steps/deploy.yml
            parameters: { env: dev }
```
- Reuse with **templates** (steps/jobs/stages) and typed `parameters:`; central templates in a separate repo via `resources: repositories:` pinned to a release tag (`ref: refs/tags/v1.2.0`).
- Org-level guardrails with `extends:` templates + "required template" checks on environments.
- `deployment` jobs with `environment:` for every deploy; approvals and checks (manual approval, branch control, business hours) configured on the environment.
- Build once, publish artifact, deploy the same artifact to each stage.
- `Cache` task keyed on lock files. `timeoutInMinutes` on jobs.
- Conditions: `condition: and(succeeded(), eq(variables['Build.SourceBranch'], 'refs/heads/main'))` for prod.

## Security
- **Service connections with workload identity federation** (no client secrets); scope to a resource group/subscription; restrict which pipelines may use them.
- Secrets in variable groups linked to **Azure Key Vault**, or the `AzureKeyVault` task; mark secret variables; never echo.
- Pin every task to its **full version**: `- task: AzureCLI@2.x.y` (with `@2` alone, new minor versions arrive without review). Only versions that exist in your organization work: copy the `Version` line at the top of the task's log. Renovate proposes newer full versions (skill `renovate`).
- Pin the agent image (`vmImage: ubuntu-24.04`). Renovate does not update `vmImage`: move to a new image on purpose (hosted image list in the Azure Pipelines docs).
- Pin Marketplace extension versions; review extensions before install.
- Script injection: `$(...)` macros are pasted into script text before it runs. Pass branch names, commit messages and parameters through `env:` and quote `"$VAR"`.
- Fork PRs (GitHub repos): keep "make secrets available to builds of forks" off.
- Limit job authorization scope to the current project; protect branches with build validation policies.

## Validate
Preview only (expands templates, runs nothing): the pipeline editor's "Validate", or REST `POST {org}/{project}/_apis/pipelines/{id}/preview?api-version=7.1` with `{"previewRun": true}`.
`az pipelines run` is **not** validation: it queues a real run that can deploy; only with approval (see `devops-core`).

## Do not
Classic release pipelines for new work · secrets in YAML or plain variables · service principal secrets when federation is available · deploy steps outside `deployment` jobs (no environment history/approvals) · unpinned template repo refs · `ubuntu-latest` · major-only task refs (`AzureCLI@2`).
