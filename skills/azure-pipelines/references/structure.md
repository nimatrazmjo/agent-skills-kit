# CI folder structure (Azure Pipelines)

```
azure-pipelines.yml                    # triggers, stages; includes templates
.azure-pipelines/
  templates/
    steps/   jobs/   stages/
renovate.json                          # repo root; see skill `renovate`
```
- Template paths are relative to the including file: from the root use `.azure-pipelines/templates/steps/<x>.yml`.
- Monorepo: `paths:` triggers, one pipeline per app when deploys differ.
