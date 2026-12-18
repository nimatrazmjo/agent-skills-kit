---
name: code-review
description: Review a diff or a set of changes for correctness, security, contract match, and stack conventions. Use after implementing a feature, before commit/PR, or when asked to review code.
---

# Code Review

Review the diff, not the whole codebase. Report findings ranked by severity: **blocker**, **should-fix**, **nit**. Each finding: file:line, problem, concrete failure scenario, fix.

## Checklist
1. **Correctness**: edge cases (empty, null, large, concurrent), error paths, off-by-one, async errors not awaited/caught.
2. **Contract**: FE calls match spec (path, verb, fields, status codes); BE responses match spec; breaking change flagged.
3. **Security**: input validated at boundary; authz checked on every endpoint (not only authn); no secrets; no SQL/template injection; no `innerHTML`/`dangerouslySetInnerHTML`/`bypassSecurityTrust*` with user data; CORS not `*` with credentials.
4. **Data**: N+1 queries; missing transaction for multi-write; missing migration; missing index for new filter.
5. **Types**: no `any`/unsafe `as`/`!` (TS), no untyped defs/`Any`/bare `type: ignore` (Python); boundaries validated (Zod / Pydantic / serializers / class-validator); no loosened tsconfig, mypy, ESLint or ruff config.
6. **Stack conventions**: new code uses only APIs stable in the installed version (preview/experimental/canary needs the user's OK); FE loading UI is a skeleton (no spinners), submits disable the button; apply the matching stack skill's "Do not" list (angular / react / nestjs / fastapi / django / docker / kubernetes / helm / terraform / opentofu / ansible / CI / argocd / cloud).
7. **Infra**: plan destroys/replacements explained; secrets not in IaC/manifests/pipelines; least privilege; versions pinned per skill `renovate` (exact image tags, semver own images, no `latest`); rollback path (see `devops-core`, `devsecops`).
8. **Tests**: new behaviour covered; tests assert behaviour, not implementation.
9. **Dependencies**: each new package justified (native, framework and existing-package options checked); frontend runtime packages approved by the user; no second package for the same job.
10. **Structure**: files in the right folder per `references/structure.md`; no cross-feature/cross-module deep imports; boundary lint (eslint-plugin-boundaries / import-linter) passes.
11. **Scope**: unrelated changes, dead code, debug logs.

Do not report style that the linter/formatter already enforces.
