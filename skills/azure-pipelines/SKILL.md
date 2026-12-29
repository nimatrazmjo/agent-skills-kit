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
  paths: { include: [api/*, azure-pipelines.yml, .azure-pipelines/*] }   # pipeline edits must trigger too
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
- Approvals and checks can't be set in YAML. Create the environment and its checks first (only the web editor auto-creates it, ungated; from a pushed edit the run fails). List this as a manual step for the user.
- Deployment jobs don't check out source: ship scripts in the artifact or add `checkout: self`. In `deploy`, current-run artifacts land in `$(Pipeline.Workspace)/<artifact>`.
- Build once, publish artifact, deploy the same artifact to each stage.
- `Cache` task keyed on lock files. `timeoutInMinutes` on jobs.
- Conditions: `condition: and(succeeded(), eq(variables['Build.SourceBranch'], 'refs/heads/main'))` for prod.

## Variables and outputs
- `${{ }}`: compile time (templates, parameters; no runtime values). `$[ ]`: runtime expression, as the whole value of a variable or condition. `$( )`: macro, expanded before a step runs.
- Set: `echo "##vso[task.setvariable variable=ver;isOutput=true]1.2.3"` in a step with `name: meta`.
- Read across stages (with `dependsOn`): `$[ stageDependencies.Build.build.outputs['meta.ver'] ]`. From a `runOnce` deployment job the job name repeats: `$[ stageDependencies.DeployDev.deploy.outputs['deploy.meta.ver'] ]` (with an environment resource: `Deploy_<resource>.meta.ver`).
- Secrets are not exported to scripts: map them, `env: { TOKEN: $(apiToken) }`.

## Security
- **Service connections with workload identity federation** (no client secrets); scope to a resource group/subscription; restrict which pipelines may use them.
- Put approvals and branch control checks on service connections and variable groups too: environment checks don't stop an edited ordinary `job` from using those resources.
- Secrets in variable groups linked to **Azure Key Vault**, or the `AzureKeyVault` task; mark secret variables; never echo.
- Pin every task to its **full version**: `- task: AzureCLI@2.x.y` (with `@2` alone, new minor versions arrive without review). Only versions that exist in your organization work: copy the `Version` line at the top of the task's log. Renovate proposes newer full versions (skill `renovate`).
- Pin the agent image (`vmImage: ubuntu-24.04`, or `ubuntu-26.04`, GA 2026-09; `ubuntu-latest` still means 24.04): choose one explicitly for new pipelines. Renovate does not update `vmImage`: move to a new image on purpose (hosted image list in the Azure Pipelines docs).
- Pin Marketplace extension versions; review extensions before install.
- Script injection: `$(...)` macros are pasted into script text before it runs. Pass branch names, commit messages and parameters through `env:` and quote `"$VAR"`.
- Fork PRs (GitHub repos): keep "make secrets available to builds of forks" off.
- Limit job authorization scope to the current project; protect branches with build validation policies.

## Validate
Preview only (expands templates, runs nothing): the pipeline editor's "Validate", or REST `POST {org}/{project}/_apis/pipelines/{id}/preview?api-version=7.1` with `{"previewRun": true, "yamlOverride": "<local root YAML>"}`. Without `yamlOverride` it expands the committed file, not your edits. Templates still come from the repo: push template changes to a branch (ask) and set `resources.repositories.self.refName`. No org access: report "not validated".
`az pipelines run` is **not** validation: it queues a real run that can deploy; only with approval (see `devops-core`).

## Do not
Classic release pipelines for new work · secrets in YAML or plain variables · service principal secrets when federation is available · deploy steps outside `deployment` jobs (no environment history/approvals) · unpinned template repo refs · `ubuntu-latest` · major-only task refs (`AzureCLI@2`).
