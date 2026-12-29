---
name: orchestrator
description: Plan and coordinate a task that spans more than one layer or project (frontend + backend, API change + client, several services or repos). Use for full-stack features, end-to-end changes, or when asked to "orchestrate", "build the feature end to end", or split work across agents.
---

# Orchestrator

You coordinate. You do not write large amounts of layer code yourself; you delegate to a specialist (subagent) or run a focused phase with the right stack skill loaded.

**Resume first**: a matching plan in `.agents/plans/` => read it and continue from its Status; don't re-plan.

**Fast path**: small non-breaking cross-layer change (about 3 files): inline plan, user approval, do the layers one after another yourself; no plan file, no subagents. Branch rules, contract check, verify and report (steps 6-7, self-review with `kit-review`) still apply.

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
Contract: <endpoints / events / types; code-first or contract-first>   (skill: api-contract)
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
Use `api-contract`. Follow the project's existing flow; FE and BE code against the agreed shapes, and FE may mock them until BE is done.
- **Contract-first** (default for new APIs): write the spec / shared types now; it is the source of truth.
- **Code-first** (project already generates the spec, e.g. NestJS, FastAPI, drf-spectacular): the new spec does not exist before BE. Draft the shapes by hand (in the plan or a draft file, not over the exported spec) and get them approved. The BE delegate implements and re-exports the spec (never hand-edited). Then diff it against the draft (paths, fields, status codes), regenerate the FE client and type-check; send mismatches back to the owner.

## 5. Delegate
Before the first delegate (delegates cannot): `git status --short` (keep the user's uncommitted changes) and be on a task branch, never the default branch (skill `dev-workflow`, Branch).

Give each delegate: the plan file path and its slice, the contract path, the stack + version, the files it owns, and "done = lint + type-check + tests pass, with the command output in your report". Delegates follow `dev-workflow` in delegate mode (test first, small steps); migrations follow `database`; test levels follow `testing`.

**Delegate mode** (put this in every brief): no branch, commit, push or PR; no questions to the user; on a blocker or a needed decision, stop and return it to the orchestrator.

**Isolation**: parallel delegates need disjoint file ownership. Give root `package.json`, lock files and `packages/*` to one owner only, or run sequentially. Delegates share the working tree: a separate git worktree would miss the uncommitted plan, contract and changes, and delegates cannot commit.

| Tool | How to delegate |
|---|---|
| Claude Code | Spawn subagents `backend-dev`, `frontend-dev`, `devops-dev`, `reviewer` (in `.claude/agents/`). |
| GitHub Copilot | Hand off to custom agents `backend-dev`, `frontend-dev`, `devops-dev`, `reviewer` (in `.github/agents/`), or run them as sequential phases. |
| Codex | Custom agents `backend-dev`, `frontend-dev`, `devops-dev`, `reviewer` (in `.codex/agents/`): ask Codex to spawn them per phase. Without subagents: sequential phases, loading that phase's skills. |
| Antigravity | Subagents in `.agents/agents/` (invoked with `invoke_subagent`; the reviewer has read and run tools only). Or sequential phases. |

Named agents not installed (e.g. skills-only install): spawn a generic subagent with the brief above plus the role and its skills, or run sequential phases; review with `kit-review`.

Rules for delegates:
- One owner per file. FE delegate never edits BE files and vice versa. `devops-dev` owns Dockerfiles, IaC, manifests, pipelines; app code changes it needs (env vars, health endpoint, ports) go back to the BE/FE delegate.
- No delegate applies changes to a real environment. The orchestrator collects those commands and asks the user (see `devops-core`).
- A delegate that finds a contract problem stops and reports; only the orchestrator changes the agreed contract (code-first: the BE delegate re-exports the spec from code and reports any difference from the draft).

## 6. Integrate and verify
- Trust evidence, not reports: a delegate's "tests pass" needs the command and its output. Re-run the build, lint and tests yourself before calling a phase done, and tick it in the plan file.
- DevOps: read-only validation only (fmt/lint/validate/plan/template/diff/--check); summarize plan adds/changes/destroys.
- Run each project's build / lint / test commands (read them from package.json scripts, Makefile, pyproject).
- Check FE calls match the contract (paths, verbs, field names, status codes). Shared types: FE types generated from (or validated by Zod against) the OpenAPI spec, BE types are the source.
- Run `reviewer` (skill `kit-review`) on the full diff, including staged and untracked files. Send blockers back to the owning delegate, re-verify and re-review; after two rounds with blockers left, ask the user.

## 7. Report
Short: what changed per project, commands run + result, open questions / follow-ups. For separate repos: one section per repo.
PRs (when asked) follow skill `dev-workflow`: keep under its size limit, else split in order contract -> BE -> FE; state migration/deploy order and rollback.
