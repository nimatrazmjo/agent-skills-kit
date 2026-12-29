---
name: dev-workflow
description: The engineering loop for any non-trivial change - clarify, plan, branch, test first, implement in small steps, verify with real command output, open a reviewable PR, handle review. Use for a non-trivial change within one layer or project, or when asked to "implement" or "open a PR" (several layers or repos: orchestrator).
---

# Development workflow

Work like an engineer on a team: every claim backed by a command you ran, every change small enough to review.

## 1. Understand before coding
- Restate the goal and acceptance criteria in 2-4 bullets. Missing behaviour, error cases, auth, data shape: ask (one batch), don't guess.
- Read the code you will touch and its tests. Find the existing pattern for the same job and follow it.
- Find the project's commands once: `package.json` scripts, `Makefile`, `pyproject.toml`, CI workflow. Note: install, build, lint, type-check, test, run.

## 2. Plan
- Non-trivial (new module, schema change, public API change, or more than ~3 files): write a short plan and get the user's OK before editing. Use `orchestrator` when more than one layer or repo is involved.
- A decision with lasting cost (new dependency, new pattern, data model, infra) gets an ADR: `docs/adr/NNNN-title.md` with Context, Decision, Alternatives, Consequences.
- Split into steps that each leave the build green. If commits were asked for, one step = one commit.

## 3. Branch
- Commit or push only when the user asked; Conventional Commits format.
- Never commit to the default branch: `git switch -c <type>/<short-desc>` (`feat/order-export`, `fix/login-redirect`).
- Delegate (spawned by `orchestrator`): no branch, commit, PR or user questions; return blockers instead.

## 4. Test first (where the code is testable)
- Bug: write the failing test that reproduces it before the fix (skill `debugging`).
- Feature: write the test for the acceptance criterion, see it fail for the right reason, then implement.
- What to test and at which level: skill `testing`.

## 5. Implement
- Smallest change that meets the criteria. No unrelated refactors, renames or formatting churn in the same diff.
- Follow the stack skill and the path rules for every file you touch.
- No new dependency without the native-first check (AGENTS.md).
- Keep the plan updated as you learn; tell the user when scope changes.

## 6. Verify (evidence, not belief)
Run, in this order, and read the output:
1. Format + lint on changed files (the post-edit hook does this per file; fix what it reports).
2. Type-check the whole project (the project's `typecheck` script, `ng build`, `mypy --strict`). `tsc --noEmit` checks nothing when the root tsconfig only has `references` (`"files": []`): use `tsc -b` there.
3. Tests: the new ones, then the full suite for the touched project.
4. Build if the project has a build step.
5. Run the feature once for real when you can (dev server + request, CLI call) and check the result.
"Done" means all of the above passed in this session. Report the commands and results. If something fails or was skipped, say so plainly. Never claim a test passes that you did not run.

## 7. Review your own diff
- `git status --short`, then `git diff HEAD` (staged + unstaged) and every untracked file, with skill `kit-review`: leftovers (debug logs, commented code, TODOs without an issue), secrets, missing error/empty/loading states, missing tests.

## 8. Pull request (when asked)
Title in Conventional Commits form. Body:
```
## What
<1-3 bullets, user-visible change>
## Why
<problem / issue link: Closes #123>
## How
<key decisions; link ADR if any>
## Verification
<commands run + result; screenshots for UI>
## Risk / rollback
<migrations, flags, config; how to revert>
```
Keep PRs small (aim < 400 changed lines excluding generated files). Split otherwise.

## 9. Review feedback
- Address every comment: fix it, or reply with the reason. Push fixes as new commits (no force-push during review unless the team asks).
- Re-run verification after each change.

## Stop and ask when
A step needs a decision that is the user's (product behaviour, new dependency, breaking API change, data deletion), a command would change a real environment (`devops-core`), or two attempts at the same failure did not work (`debugging`).
