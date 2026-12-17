---
name: azure-pipelines
description: Azure DevOps YAML pipelines — stages/jobs/steps, templates and extends for reuse, deployment jobs with environments and approvals/checks, variable groups linked to Key Vault, service connections with workload identity federation, triggers and path filters, caching, artifacts. Use when writing, changing, or reviewing azure-pipelines.yml or Azure DevOps pipeline templates.
---

# Azure Pipelines (YAML)

CI folder layout: see `github-actions` skill `references/structure.md` (Azure section).

YAML pipelines only; no new Classic build/release pipelines.

## Structure
```yaml
trigger:
  branches: { include: [main] }
  paths: { include: [api/*] }
pr:
  branches: { include: [main] }
pool: { vmImage: ubuntu-latest }
stages:
- stage: Build
  jobs:
  - job: build
    steps:
    - template: templates/steps/node-build.yml
    - publish: $(Build.ArtifactStagingDirectory)
      artifact: drop
- stage: DeployDev
  dependsOn: Build
  jobs:
  - deployment: deploy
    environment: dev
    strategy:
      runOnce:
        deploy:
          steps:
          - download: current
            artifact: drop
          - template: templates/steps/deploy.yml
            parameters: { env: dev }
```
- Reuse with **templates** (steps/jobs/stages) and typed `parameters:`; central templates in a separate repo via `resources: repositories:` pinned to a tag/ref.
- Org-level guardrails with `extends:` templates + "required template" checks on environments.
- `deployment` jobs with `environment:` for every deploy; approvals and checks (manual approval, branch control, business hours) configured on the environment.
- Build once, publish artifact, deploy the same artifact to each stage.
- `Cache@2` task keyed on lock files. `timeoutInMinutes` on jobs.
- Conditions: `condition: and(succeeded(), eq(variables['Build.SourceBranch'], 'refs/heads/main'))` for prod.

## Security
- **Service connections with workload identity federation** (no client secrets); scope to a resource group/subscription; restrict which pipelines may use them.
- Secrets in variable groups linked to **Azure Key Vault**, or `AzureKeyVault@2` task; mark secret variables; never echo.
- Pin task major versions (`AzureCLI@2`) and Marketplace extension versions; review extensions before install.
- Limit job authorization scope to the current project; protect branches with build validation policies.

## Validate
Run with "Validate"/preview in the UI or `az pipelines run` on a branch; template expansion errors show at queue time. Check expanded YAML in the run logs.

## Do not
Classic release pipelines for new work · secrets in YAML or plain variables · service principal secrets when federation is available · deploy steps outside `deployment` jobs (no environment history/approvals) · unpinned template repo refs.
