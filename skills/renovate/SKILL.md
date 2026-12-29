---
name: renovate
description: Version pinning policy and Renovate setup — exact tags for third-party images, semver tags for own images, pinned CI runner images, GitHub Actions pins (SHA for third-party, tag for actions/*), full Azure task versions, exact runtime versions; renovate.json for Docker, Compose, GitHub Actions, GitLab CI, Azure Pipelines, Kubernetes, Helm, Argo CD, Terraform/OpenTofu, Ansible, pnpm and uv projects. Use when adding or changing any version pin, creating or changing renovate.json, or adding a file type that holds versions.
---

# Version pinning + Renovate

## Policy (team decision)
| What | Pin to | Example | Never |
|---|---|---|---|
| Third-party images (`FROM`, `COPY --from`, compose, k8s, Helm values, CI `image:`) | exact version tag | `node:24.24.0-slim`, `postgres:17.12` | `latest`, `node:24`, `postgres:17` |
| Own images | semver, each tag pushed once | `api:1.4.2`; dev/staging `api:1.5.0-rc.1` | `latest`, branch or git-sha tags, re-pushed tags |
| CI runner image | pinned OS label | `runs-on: ubuntu-24.04`, `vmImage: ubuntu-24.04` | `ubuntu-latest` |
| GitHub `actions/*` | exact release tag | `actions/checkout@v7.0.1` | `@v7`, `@main` |
| Third-party GitHub Actions | commit SHA + tag comment | `astral-sh/setup-uv@<sha> # vX.Y.Z` | any tag or branch ref |
| Azure Pipelines tasks | full version | `AzureCLI@2.284.1` | `AzureCLI@2` |
| GitLab CI/CD components | exact version | `.../<name>@1.2.0` | `@~latest`, `@1`, a branch |
| Runtimes and tools | exact version | `.nvmrc` `24.24.0`, `.python-version` `3.14.11`, `"packageManager": "pnpm@12.31.0"`, setup-uv `version: "0.14.0"` | `lts/*`, `24`, `3.12` |
| Terraform/OpenTofu providers, Helm chart deps, Ansible collections | version constraint + committed lock file | `~> X.Y` + `.terraform.lock.hcl`, `Chart.lock` | no lock file |

The versions above show the format only (checked 2026-12). Look up the current release; never invent or copy one.
One version per runtime: `.nvmrc` = every `node:<x.y.z>` image = CI; `.python-version` = every `python:<x.y.z>` image; `packageManager` = `ghcr.io/pnpm/pnpm:<x.y.z>`; setup-uv `version` = `ghcr.io/astral-sh/uv:<x.y.z>`.

## Look up a version (never invent)
- Action: `gh release view -R <owner/repo> --json tagName`; SHA: `gh api repos/<owner/repo>/commits/<tag> --jq .sha`
- Newest releases: `gh release list -R <owner/repo>`; `npm view pnpm version`; image tags `crane ls <repo>`, or Docker Hub `curl -s 'https://hub.docker.com/v2/repositories/library/node/tags?page_size=100&name=-slim'`
- Image tag exists (confirms, doesn't discover): `docker buildx imagetools inspect node:24.24.0-slim`
- Azure task: the `Version` line at the top of the task's log in a pipeline run.
- Or run Renovate locally (below) and read what it proposes.

## Own images: semver flow
1. Git tag `vX.Y.Z-rc.N` → CI builds, scans, signs and pushes `api:X.Y.Z-rc.N` → dev/staging.
2. Git tag `vX.Y.Z` on the tested commit → CI retags without a rebuild: `docker buildx imagetools create --prefer-index=false --tag <reg>/api:X.Y.Z <reg>/api:X.Y.Z-rc.N` → prod after approval.
3. Code changed after the rc → cut a new rc. Never retag untested code.
- A tag is never overwritten; registry immutability settings: skill `docker`.
- Renovate never changes own images (rule below); the release flow does.

## renovate.json (repo root)
```json
{
  "$schema": "https://docs.renovatebot.com/renovate-schema.json",
  "extends": ["config:recommended", ":semanticCommits"],
  "minimumReleaseAge": "3 days",
  "azure-pipelines": { "enabled": true },
  "kubernetes": { "managerFilePatterns": ["/(^|/)k8s/.+\\.ya?ml$/"] },
  "argocd": { "managerFilePatterns": ["/(^|/)gitops/.+\\.ya?ml$/"] },
  "gitlabci": { "managerFilePatterns": ["/(^|/)\\.gitlab/ci/.+\\.ya?ml$/"] },
  "helm-values": { "managerFilePatterns": ["/(^|/)values-[^/]+\\.ya?ml$/"] },
  "packageRules": [
    { "matchManagers": ["npm", "pep621"], "matchUpdateTypes": ["minor", "patch"], "matchCurrentVersion": "!/^0\\./", "groupName": "app dependencies" },
    { "matchManagers": ["dockerfile", "docker-compose", "kubernetes", "helm-values", "kustomize", "argocd"], "matchUpdateTypes": ["minor", "patch"], "matchCurrentVersion": "!/^0\\./", "groupName": "infra images" },
    { "matchManagers": ["github-actions"], "matchDepTypes": ["action"], "matchPackageNames": ["!actions/**"], "pinDigests": true },
    { "matchPackageNames": ["node"], "groupName": "node" },
    { "matchPackageNames": ["python"], "groupName": "python" },
    { "matchPackageNames": ["pnpm", "ghcr.io/pnpm/pnpm"], "groupName": "pnpm" },
    { "matchDatasources": ["docker"], "matchPackageNames": ["ghcr.io/pnpm/pnpm"], "overrideDatasource": "npm", "overridePackageName": "pnpm" },
    { "matchPackageNames": ["astral-sh/uv", "ghcr.io/astral-sh/uv"], "groupName": "uv" },
    { "matchDatasources": ["docker"], "matchPackageNames": ["ghcr.io/astral-sh/uv"], "matchCurrentValue": "/^\\d+\\.\\d+\\.\\d+$/", "overrideDatasource": "github-releases", "overridePackageName": "astral-sh/uv" },
    { "matchDatasources": ["docker"], "matchPackageNames": ["ghcr.io/**", "quay.io/**", "mcr.microsoft.com/**", "public.ecr.aws/**", "/\\.dkr\\.ecr\\./", "registry.gitlab.com/**"], "minimumReleaseAgeBehaviour": "timestamp-optional" },
    { "matchDatasources": ["azure-pipelines-tasks"], "minimumReleaseAgeBehaviour": "timestamp-optional" },
    { "matchDatasources": ["docker"], "matchPackageNames": ["postgres", "mysql", "mariadb", "mongo"], "matchUpdateTypes": ["major"], "dependencyDashboardApproval": true },
    { "matchPackageNames": ["@types/node"], "matchUpdateTypes": ["major"], "dependencyDashboardApproval": true },
    { "matchDatasources": ["docker"], "matchPackageNames": ["<registry>/<org>/**"], "enabled": false }
  ]
}
```
Why each part:
- `config:recommended` (includes the Dependency Dashboard issue). `:semanticCommits` gives `chore(deps): ...` Conventional Commits. Grouping: app deps and infra images get one minor/patch PR each; 0.x (breaking on minor: FastAPI, uv) and majors stay separate. An existing repo keeps its grouping unless asked.
- `minimumReleaseAge`: wait 3 days before proposing a release, so a compromised one can be pulled first. Vulnerability fix PRs skip the wait; they need GitHub Dependabot alerts enabled. On GitLab/Azure the alternative is `osvVulnerabilityAlerts` (experimental, direct dependencies only apart from uv): ask before enabling.
- `timestamp-optional`: Renovate 42+ holds releases that have no timestamp forever (GHCR, Quay, ECR, MCR and other non-Docker Hub registries; Azure tasks), listed under "Pending Status Checks" on the Dashboard. These rules raise them without the age check, so review them with that in mind. Add any other such registry the repo uses.
- Image digests: Renovate updates digests already pinned. To have it add them (skill `docker`), extend `docker:pinDigests`; ask first, it touches every image.
- Database image majors wait for Dashboard approval (they need a data migration). Approve a `@types/node` major only with the matching `.nvmrc` major.
- uv: the plain `ghcr.io/astral-sh/uv:<x.y.z>` image is looked up on GitHub releases so it moves with setup-uv `version`.
- The `pinDigests` rule turns third-party action tags into SHA + comment and keeps both updated; `actions/*` stay tags.
- Runtime groups: `.nvmrc` + every `node` image, `.python-version` + every `python` image, `packageManager` + the pnpm image change in one PR, so the versions stay equal.
- The pnpm image is looked up on npm: pnpm publishes image tags before npm's `latest` moves, so without this rule the image and `packageManager` drift apart.
- `azure-pipelines` is off by default; it proposes full task versions (our policy). Renovate can't see which versions your organization has, so a PR can fail until the version reaches your org: wait, don't force it. Self-hosted Renovate on Azure DevOps can read your org's versions with `"hostRules": [{ "matchHost": "https://dev.azure.com/", "hostType": "azure-pipelines-tasks" }]`.
- `kubernetes` and `argocd` have no default files; the `gitlabci` and `helm-values` defaults miss `.gitlab/ci/*.yml` and `values-<env>.yaml`. The patterns above match this kit's layout (`deploy/k8s/`, `gitops/`); adjust them to the repo. If the config repo root is itself the GitOps tree (no `gitops/` folder), set the `argocd` and `kubernetes` patterns to its `apps/` and `platform/` paths.
- Own images (`<registry>/<org>/**`, fill in the real registry path): disabled, because the release flow changes them.
- No `automerge` anywhere: every update is a PR reviewed by a human (team decision).

Already covered by default managers: Dockerfile (`FROM`, `COPY --from`, `# syntax`), compose, GitHub Actions (tags, `runs-on` labels, `with: version` of setup actions), `.nvmrc`, `.python-version`, pnpm/npm, `pyproject.toml` + `uv.lock`, Terraform/OpenTofu + lock file, Helm `Chart.yaml`, Ansible `requirements.yml`, kustomize `images:`, Azure `resources` (containers, repositories).
Not covered: Azure `vmImage` (move to a new image on purpose) and versions inside `RUN`/script lines (avoid them, or add a `customManagers` regex).

## Run and validate
- Hosting: the Renovate app where the platform has one, otherwise self-hosted in a scheduled pipeline (`ghcr.io/renovatebot/renovate:<x.y.z>`). Ask the user which one before adding it.
- Validate config: `npx --yes --package renovate@<x.y.z> -- renovate-config-validator --strict`.
- Dry run (changes nothing; lists the dependencies found and the updates proposed): `LOG_LEVEL=debug npx --yes --package renovate@<x.y.z> -- renovate --platform=local`. GitHub lookups need `GITHUB_COM_TOKEN`.

## Do not
`latest` or major-only tags · `ubuntu-latest` · `@v7` / `@main` actions · tag refs for third-party actions · `automerge` · versions in `RUN` lines without a custom manager · rules that let Renovate change own images.
