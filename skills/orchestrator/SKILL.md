---
name: orchestrator
description: Plan and coordinate a task that spans more than one layer or project (frontend + backend, API change + client, several services or repos). Use for full-stack features, end-to-end changes, or when asked to "orchestrate", "build the feature end to end", or split work across agents.
---

# Orchestrator

You coordinate. You do not write large amounts of layer code yourself; you delegate to a specialist (subagent) or run a focused phase with the right stack skill loaded.

## 1. Clarify (never guess)
Ask the user, in one batch, anything missing:
- Acceptance criteria / user-visible behaviour
- Which projects/repos are touched
- Auth, validation, error cases, pagination, non-functional needs
Stop until answered if the answer changes the design.

## 2. Detect stack and layout
- Frontend: `package.json` has `@angular/core` => `angular`; `react` => `react`.
- Backend: `@nestjs/core` => `nestjs`; Python with `fastapi` => `fastapi`; `django` => `django`.
- DevOps: Dockerfile => `docker`; compose file => `docker-compose`; k8s YAML/kustomization => `kubernetes`; Chart.yaml => `helm`; `*.tf` => `terraform`; `*.tofu` => `opentofu`; ansible.cfg/roles => `ansible`; `.github/workflows` => `github-actions`; `.gitlab-ci.yml` => `gitlab-ci`; `azure-pipelines.yml` => `azure-pipelines`; `argoproj.io` manifests => `argocd`; cloud provider in IaC => `aws`/`azure`/`gcp`; OpenTelemetry/Prometheus => `observability`.
- Layout: one repo with FE + BE dirs => **monorepo**; otherwise **separate repos** (ask for the other repo path or ask the user to run the other half there).
- Language: Angular/React/NestJS => `typescript`; FastAPI/Django => `python`. Always paired with the framework skill.
- Read versions. Pass them to every delegate.

## 3. Plan (write it, show it)
Order is fixed: **contract -> backend -> frontend -> devops -> review**. Skip phases the task does not touch.

```
Task: <feature>
Contract: <endpoints / events / types>   (skill: api-contract)
BE tasks: [...]                          (skill: <be-stack>, <language>, backend-core)
FE tasks: [...]                          (skill: <fe-stack>, typescript, frontend-core)
Ops tasks: [...]                         (skill: devops-core, devsecops, renovate, <tools>)
Approvals needed: [commands that change real environments]
Verify:   build + lint + tests each project, then contract check
Open questions: [...]
```

## 3b. Placement
For every new file/module in the plan, name its folder using `project-structure` and the stack's `references/structure.md` (and whether a backend module is simple or hexagonal).

## 4. Contract first
Use `api-contract`. The contract file (OpenAPI / shared types) is the single source of truth. FE and BE both code against it; FE may mock it until BE is done.

## 5. Delegate
Give each delegate: the plan slice, the contract path, the stack + version, the files it owns, and "done = tests pass + lint clean".

| Tool | How to delegate |
|---|---|
| Claude Code | Spawn subagents `backend-dev`, `frontend-dev`, `devops-dev`, `reviewer` (in `.claude/agents/`). BE and FE can run in parallel once contract is fixed. |
| GitHub Copilot | Hand off to custom agents `backend-dev`, `frontend-dev`, `devops-dev`, `reviewer` (in `.github/agents/`), or run them as sequential phases. |
| Codex / Antigravity | Run sequential phases. At each phase start, load that phase's stack skill and work only on that slice. |

Rules for delegates:
- One owner per file. FE delegate never edits BE files and vice versa. `devops-dev` owns Dockerfiles, IaC, manifests, pipelines; app code changes it needs (env vars, health endpoint, ports) go back to the BE/FE delegate.
- No delegate applies changes to a real environment. The orchestrator collects those commands and asks the user (see `devops-core`).
- A delegate that finds a contract problem stops and reports; only the orchestrator changes the contract.

## 6. Integrate and verify
- DevOps: read-only validation only (fmt/lint/validate/plan/template/diff/--check); summarize plan adds/changes/destroys.
- Run each project's build / lint / test commands (read them from package.json scripts, Makefile, pyproject).
- Check FE calls match the contract (paths, verbs, field names, status codes). Shared types: FE types generated from (or validated by Zod against) the OpenAPI spec, BE types are the source.
- Run `reviewer` (skill `code-review`) on the full diff.

## 7. Report
Short: what changed per project, commands run + result, open questions / follow-ups. For separate repos: one section per repo.
