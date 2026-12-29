---
name: testing
description: Test strategy across stacks - what to test at which level (unit, integration, contract, end-to-end, accessibility), test data, flaky tests, coverage that means something. Use when planning tests for a feature, adding e2e/Playwright or contract tests, writing a test plan, or when tests are slow or flaky. Framework syntax is in the stack skills and testing rules.
---

# Testing strategy

Per-file rules (folders, Vitest/pytest style, mocking boundaries): path rules `testing-typescript` / `testing-python`, which load by file path when you touch test files. This skill decides what to test and where.

**A failing test means fix the code.** Never loosen assertions, edit expected values, update snapshots, mock the failing part, skip or raise timeouts without stating why the intended behaviour changed.

Existing project: keep its runner, layout and test location.

## Levels: most tests low, few high
| Level | Tests | Speed / count | Tools |
|---|---|---|---|
| Unit | pure logic: domain rules, mappers, validators, reducers, pipes | ms, many | Vitest, pytest |
| Integration | one service with its real DB, real HTTP layer, real framework wiring | 10-100 ms, per endpoint and error path | supertest / Nest testing module, `httpx.AsyncClient`, Django `APIClient`, test DB container |
| Component (FE) | a component with its template, inputs, user events, mocked network (MSW) | fast, per state (loading skeleton, error, empty, data) | Testing Library, Angular TestBed |
| Contract | API responses match the OpenAPI spec (skill `api-contract`); FE parses with the same schemas | per endpoint | Schemathesis (`uvx schemathesis run ./openapi.yaml --url http://localhost:8000 -H "Authorization: Bearer $TOKEN"`), Zod schemas in FE tests |
| End-to-end | critical user journeys through the real UI + API | seconds, few (login, checkout, the money paths) | Playwright |
| Accessibility | automated WCAG checks on key pages, plus keyboard paths in e2e | per page | `@axe-core/playwright` |

Playwright, `@axe-core/playwright`, MSW and Schemathesis are dev-only: use what the project has; before adding one, say why the existing tools can't do the job (AGENTS.md).

Schemathesis sends generated writes (POST/PUT/DELETE): only against a local or CI app with a disposable seeded DB, never shared or production. Without the auth header, protected endpoints mostly just return 401.

Pick the lowest level that can catch the bug. A rule tested in e2e that could be a unit test is slow and flaky.

## What every feature needs
- The acceptance criteria as tests (written first where possible: skill `dev-workflow`).
- Every error status in the contract (400/401/403/404/409/422) at integration level, including "other user's object" for authorization.
- FE: loading (skeleton), error, empty and data states; form validation errors; disabled submit while pending.
- A regression test for each bug fixed (skill `debugging`).

## E2E and accessibility (Playwright)
- Location: `test/e2e/` (TS), `tests/e2e/` (Python), or an `e2e/` app in a monorepo. NestJS `test/e2e/*.e2e-spec.ts` (supertest, no browser) counts as Integration above, not Playwright. Run against a built app with a seeded test DB; never against shared or production data.
- Select by role, label and text (`getByRole`, `getByLabel`); no CSS/XPath selectors tied to markup.
- Wait on UI state with web-first assertions (`await expect(locator).toBeVisible()`), never fixed sleeps.
- Each test creates its own data (API call or seed helper) and does not depend on another test.
- Auth: log in once in a setup project and reuse `storageState`; gitignore `playwright/.auth/`. Tests that change server state: one account per parallel worker.
- Traces: `trace: 'retain-on-failure'` (default is off; `'on-first-retry'` needs retries). Traces and reports hold tokens and cookies: test accounts only, short artifact retention.
- Accessibility check on every key page:
```ts
test('orders page has no detectable WCAG A/AA violations', async ({ page }) => {
  await page.goto('/orders');
  await expect(page.getByRole('heading', { name: 'Orders' })).toBeVisible();
  const results = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze();
  expect(results.violations).toEqual([]);
});
```
  axe finds part of the problems only; keep keyboard-only journeys (Tab order, focus after dialog close) in e2e too.

## Test data
- Factories/builders with valid defaults, override only what the test is about.
- No production data in tests or fixtures. Fake personal data only.
- Time, randomness, IDs: inject or freeze them.

## Flaky tests
- A flaky test is a bug. Reproduce with repeat runs (Playwright `--repeat-each=20`, pytest-repeat `--count=20` if installed, or a shell loop), find the race or shared state, fix it.
- Quarantine only with an issue link and an owner; never delete or `skip` silently. No blanket retries to hide it.

## Coverage
- Coverage shows untested code; it is not a goal. Review that changed lines are covered and that assertions check results.
- For each new test, break or invert the behaviour once, confirm the test fails, then restore.

## In CI
Unit + integration + component on every PR; contract and e2e on every PR for the affected apps (move to nightly only when the suite is too slow to gate merges); fail the build on any test or a11y failure. Upload Playwright traces/reports on failure.
