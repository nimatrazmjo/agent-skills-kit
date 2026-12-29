---
name: debugging
description: Systematic debugging - reproduce, isolate, find the root cause, fix with a regression test, verify. Use when something is broken, a test fails, there is an error message or stack trace, behaviour differs between environments, or after a deploy something stopped working.
---

# Debugging

No guessing loops. Each step produces evidence; each fix is proven by a check that failed before it.

**Production down or degraded?** Mitigate first (rollback, feature flag) with the user's approval (`devops-core`), then debug.

## 1. Reproduce
- Get the exact symptom: full error text, stack trace, request/response, input data, environment, version/commit, when it started.
- Make it happen on demand with the smallest command: one failing test, one `curl`, one script. If you cannot reproduce it, say so and collect more data (logs, traces, metrics: skill `observability`) instead of changing code.

## 2. Isolate
- Read the stack trace from the first frame in your code. Read the code there and its callers.
- Narrow the cause: binary-search inputs, comment out halves, `git bisect` between a good and a bad commit (`git bisect start; git bisect bad; git bisect good <sha>; git bisect run <test cmd>`; `git bisect reset` when done). Needs a clean tree; keep the test script outside the repo, since a new test does not exist on old commits.
- Check what changed: `git log -p` on the area, dependency bumps (lock file diff), config/env differences, data differences.
- Form one hypothesis at a time and test it with an observation (log line, debugger, assertion), not with a fix.

## 3. Root cause
- Explain the cause in one or two sentences, including why it was not caught. "Added a null check" is not a root cause; "the API returns `items: null` for empty results and the client assumed an array" is.
- Look for the same bug pattern elsewhere (grep for it).

## 4. Fix
- First write a regression test that fails for the reported reason. Where no test can reach the bug (config, environment, infrastructure), use a scripted reproduction or read-only check that fails before and passes after. Then fix the cause, not the symptom: no swallowed exceptions, no `try/except: pass`, no retries hiding a logic bug, no disabled tests or lint rules.
- Keep the fix minimal; separate refactors into their own change.

## 5. Verify
- The regression test (or scripted check) passes; the full suite of the project passes; the original reproduction command now gives the right result.
- Report: symptom, root cause, fix, test added, commands run.

## Rules
- Two failed fix attempts for the same symptom: stop, summarize what you learned, and ask the user. Do not keep trying random changes.
- Remove temporary logging and debug code before you finish.
- Production incidents: debug on a copy of the data, not on production.
- Never "fix" by loosening types (`any`, `# type: ignore`), skipping validation, or catching and ignoring errors.
