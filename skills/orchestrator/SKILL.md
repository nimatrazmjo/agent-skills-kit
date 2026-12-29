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

## 3. Plan (write it to a file, show it, get approval)
Write the plan to `.agents/plans/<YYYY-MM-DD>-<slug>.md` (commit it with the work if the team wants a record). It is the shared state across phases, sessions and tools: each phase updates its checkboxes and notes. Show it to the user and **wait for approval before any phase starts**.

Order: **contract -> backend + frontend -> devops -> review**. Backend and frontend run in parallel only under the isolation rule in step 5; otherwise backend first. Skip phases the task does not touch. Fill in placement (next section) before asking for approval.

```
Task: <feature>
Acceptance criteria: [...]
Contract: <endpoints / events / types>   (skill: api-contract)
BE tasks: [...]                          (skill: <be-stack>, <language>, backend-core)
FE tasks: [...]                          (skill: <fe-stack>, typescript, frontend-core)
Ops tasks: [...]                         (skill: devops-core, devsecops, renovate, <tools>)
Approvals needed: [commands that change real environments]
Verify:   build + lint + tests each project, then contract check
Status:   - [ ] contract  - [ ] backend  - [ ] frontend  - [ ] devops  - [ ] review
Open questions: [...]
```

## 3b. Placement (part of the plan)
For every new file/module in the plan, name its folder using `project-structure` and the stack's `references/structure.md` (and whether a backend module is simple or hexagonal).

## 4. Contract first
Use `api-contract`. The contract file (OpenAPI / shared types) is the single source of truth. FE and BE both code against it; FE may mock it until BE is done.

## 5. Delegate
Give each delegate: the plan file path and its slice, the contract path, the stack + version, the files it owns, and "done = lint + type-check + tests pass, with the command output in your report". Delegates follow `dev-workflow` in delegate mode (test first, small steps); migrations follow `database`; test levels follow `testing`.

**Delegate mode** (put this in every brief): no branch, commit, push or PR; no questions to the user; on a blocker or a needed decision, stop and return it to the orchestrator.

**Isolation**: parallel delegates need disjoint file ownership. Give root `package.json`, lock files and `packages/*` to one owner only, or run sequentially (or use one git worktree per delegate).

| Tool | How to delegate |
|---|---|
| Claude Code | Spawn subagents `backend-dev`, `frontend-dev`, `devops-dev`, `reviewer` (in `.claude/agents/`). |
| GitHub Copilot | Hand off to custom agents `backend-dev`, `frontend-dev`, `devops-dev`, `reviewer` (in `.github/agents/`), or run them as sequential phases. |
| Codex | Custom agents `backend-dev`, `frontend-dev`, `devops-dev`, `reviewer` (in `.codex/agents/`): ask Codex to spawn them per phase. Without subagents: sequential phases, loading that phase's skills. |
| Antigravity | Subagents in `.agents/agents/` (invoked with `invoke_subagent`; the reviewer has read and run tools only). Or sequential phases. |

Rules for delegates:
- One owner per file. FE delegate never edits BE files and vice versa. `devops-dev` owns Dockerfiles, IaC, manifests, pipelines; app code changes it needs (env vars, health endpoint, ports) go back to the BE/FE delegate.
- No delegate applies changes to a real environment. The orchestrator collects those commands and asks the user (see `devops-core`).
- A delegate that finds a contract problem stops and reports; only the orchestrator changes the contract.

## 6. Integrate and verify
- Trust evidence, not reports: a delegate's "tests pass" needs the command and its output. Re-run the build, lint and tests yourself before calling a phase done, and tick it in the plan file.
- DevOps: read-only validation only (fmt/lint/validate/plan/template/diff/--check); summarize plan adds/changes/destroys.
- Run each project's build / lint / test commands (read them from package.json scripts, Makefile, pyproject).
- Check FE calls match the contract (paths, verbs, field names, status codes). Shared types: FE types generated from (or validated by Zod against) the OpenAPI spec, BE types are the source.
- Run `reviewer` (skill `kit-review`) on the full diff, including staged and untracked files. Send blockers back to the owning delegate, re-verify and re-review; after two rounds with blockers left, ask the user.

## 7. Report
Short: what changed per project, commands run + result, open questions / follow-ups. For separate repos: one section per repo.
